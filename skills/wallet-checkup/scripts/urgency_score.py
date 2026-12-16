#!/usr/bin/env python3
"""Zero-dependency approval urgency ranker, total wallet urgency scorer (0-100), and concise table renderer."""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path
from typing import Any

URGENCY_ORDER: tuple[str, ...] = ("CRITICAL", "HIGH", "MID", "LOW", "SKIP")

_CONTROL_RE = re.compile(r"[\x00-\x1f\x7f]")
_INVISIBLE_UNICODE_RE = re.compile(r"[\u200b-\u200f\u202a-\u202e\u2066-\u2069\ufeff]")
_URL_RE = re.compile(r"https?://[^\s<>\"')]+")

_VALID_PROTOCOL_TIERS = frozenset({"LOW_RISK", "MID_RISK", "HIGH_RISK", "CRITICAL", "UNKNOWN"})

_PROTOCOL_TIER_ALIASES = {
    "LOW": "LOW_RISK",
    "LOW RISK": "LOW_RISK",
    "LOW_RISK": "LOW_RISK",
    "SAFE": "LOW_RISK",
    "MID": "MID_RISK",
    "MID RISK": "MID_RISK",
    "MID_RISK": "MID_RISK",
    "MEDIUM": "MID_RISK",
    "MEDIUM_RISK": "MID_RISK",
    "HIGH": "HIGH_RISK",
    "HIGH RISK": "HIGH_RISK",
    "HIGH_RISK": "HIGH_RISK",
    "CRITICAL": "CRITICAL",
    "CRITICAL / DO NOT USE": "CRITICAL",
    "DO NOT USE": "CRITICAL",
    "UNKNOWN": "UNKNOWN",
    "": "UNKNOWN",
}


def sanitize_cell(text: Any, max_len: int = 64) -> str:
    """Sanitize untrusted on-chain text so it cannot inject prompts or break Markdown tables."""
    if text is None:
        return ""
    raw = text if isinstance(text, str) else str(text)
    if max_len <= 0:
        return ""

    cleaned = raw.replace("\r", " ").replace("\n", " ").replace("\t", " ")
    cleaned = _CONTROL_RE.sub("", cleaned)
    cleaned = _INVISIBLE_UNICODE_RE.sub("", cleaned)
    cleaned = cleaned.replace("`", "").replace("|", "/").replace("[", "").replace("]", "")
    cleaned = _URL_RE.sub("[redacted-url]", cleaned)
    cleaned = re.sub(r"\s+", " ", cleaned).strip()

    if len(cleaned) > max_len:
        if max_len <= 3:
            return cleaned[:max_len]
        return cleaned[: max_len - 3].rstrip() + "..."
    return cleaned


def _normalize_protocol_tier(raw_tier: Any) -> tuple[str, str | None]:
    if raw_tier is None:
        return "UNKNOWN", None
    key = sanitize_cell(str(raw_tier), max_len=32).upper()
    if key in _PROTOCOL_TIER_ALIASES:
        return _PROTOCOL_TIER_ALIASES[key], None
    return "UNKNOWN", f"Unrecognized protocol_tier '{key}'; defaulted to UNKNOWN"


def _to_float(value: Any, default: float = 0.0) -> float:
    if isinstance(value, bool) or value is None:
        return default
    if isinstance(value, (int, float)):
        return max(0.0, float(value))
    if isinstance(value, str):
        try:
            return max(0.0, float(value.strip().replace("$", "").replace(",", "")))
        except ValueError:
            return default
    return default


def _safe_url(raw_url: Any) -> str | None:
    if not isinstance(raw_url, str):
        return None
    stripped = raw_url.strip()
    if stripped.startswith(("https://", "http://")) and not any(ch in stripped for ch in (" ", "\n", "\r", ")")):
        return stripped
    return None


def classify_approval_urgency(item: dict[str, Any]) -> dict[str, Any]:
    """Rank an individual approval/permission using is-protocol-safe risk tiers plus live exposure."""
    protocol_tier, tier_warning = _normalize_protocol_tier(item.get("protocol_tier"))
    value_usd = _to_float(item.get("value_at_risk_usd"), default=0.0)
    has_active_nfts = bool(item.get("has_active_nfts", False))
    unlimited = bool(item.get("unlimited", True))
    is_eip7702 = bool(item.get("is_eip7702_delegation", False))
    is_perm_delegate = bool(item.get("is_permanent_delegate", False))
    is_gas_scam = bool(item.get("is_gas_scam_trap", False))
    active_exposure = has_active_nfts or value_usd > 0.0

    if is_gas_scam:
        urgency = "SKIP"
        action = "Do NOT revoke (gas scam)"
        default_reason = "Unsolicited spam token; revoking may drain excessive gas"
    elif is_eip7702:
        urgency = "CRITICAL"
        action = "Revoke NOW"
        default_reason = "Unexpected EIP-7702 EOA delegation"
    elif is_perm_delegate:
        urgency = "CRITICAL"
        action = "Exit / sell NOW"
        default_reason = "Token-2022 mint-level Permanent Delegate (cannot be revoked by holder)"
    elif protocol_tier == "CRITICAL":
        urgency = "CRITICAL"
        action = "Revoke NOW"
        default_reason = "Exploited, dead, or malicious spender"
    elif protocol_tier in ("HIGH_RISK", "UNKNOWN") and active_exposure:
        urgency = "CRITICAL"
        action = "Revoke NOW"
        default_reason = "Active funds or NFTs exposed to high-risk/unknown spender"
    elif protocol_tier in ("HIGH_RISK", "UNKNOWN"):
        urgency = "HIGH"
        action = "Revoke NOW"
        default_reason = "High-risk, deprecated, or unknown spender (re-use hazard)"
    elif protocol_tier == "MID_RISK" and unlimited and (has_active_nfts or value_usd >= 10.0):
        urgency = "HIGH"
        action = "Revoke NOW"
        default_reason = "Unlimited approval on active value to mid-risk protocol"
    elif protocol_tier == "MID_RISK":
        urgency = "MID"
        action = "Revoke soon"
        default_reason = "Stale mid-risk protocol or router approval"
    elif protocol_tier == "LOW_RISK" and unlimited and (has_active_nfts or value_usd >= 100.0):
        urgency = "MID"
        action = "Revoke soon"
        default_reason = "Unlimited approval on significant active balance"
    else:
        urgency = "LOW"
        action = "Still revoke (good practice)"
        default_reason = "Low-risk protocol with minimal or zero exposure; revoke to stay clean"

    at_risk_parts: list[str] = []
    if is_gas_scam:
        at_risk_label = "Gas trap"
    else:
        if value_usd > 0:
            at_risk_parts.append(f"${value_usd:,.2f}" if value_usd < 100 else f"${value_usd:,.0f}")
        if has_active_nfts:
            nft_label = sanitize_cell(item.get("nft_count_label") or "NFTs", max_len=24)
            at_risk_parts.append(nft_label)
        at_risk_label = " + ".join(at_risk_parts) if at_risk_parts else "$0"

    return {
        "urgency": urgency,
        "action": action,
        "chain": sanitize_cell(item.get("chain") or "Unknown", max_len=32),
        "asset": sanitize_cell(item.get("asset") or "Unknown", max_len=48),
        "spender": sanitize_cell(item.get("spender") or "Unknown", max_len=48),
        "protocol_tier": protocol_tier,
        "value_at_risk_usd": value_usd,
        "has_active_nfts": has_active_nfts,
        "at_risk_label": at_risk_label,
        "revoke_url": _safe_url(item.get("revoke_url")),
        "reason": sanitize_cell(item.get("reason") or default_reason, max_len=96),
        "warning": tier_warning,
    }


def _urgency_level_from_score(score: int) -> tuple[str, str]:
    if score >= 75:
        return "CRITICAL", "Act NOW"
    if score >= 50:
        return "HIGH", "Act today"
    if score >= 25:
        return "MID", "Clean up soon"
    return "LOW", "Routine cleanup"


def score_wallet_urgency(
    approvals: list[dict[str, Any]],
    positions: list[dict[str, Any]] | None = None,
    health_flags: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Compute a 0-100 Total Urgency Score and group every approval from CRITICAL to LOW/SKIP."""
    warnings: list[str] = []
    ranked_approvals: list[dict[str, Any]] = []

    for idx, raw in enumerate(approvals or []):
        if not isinstance(raw, dict):
            warnings.append(f"Skipped non-object approval entry at index {idx}")
            continue
        ranked = classify_approval_urgency(raw)
        if ranked.get("warning"):
            warnings.append(str(ranked["warning"]))
        ranked_approvals.append(ranked)

    grouped: dict[str, list[dict[str, Any]]] = {tier: [] for tier in URGENCY_ORDER}
    for row in ranked_approvals:
        grouped[row["urgency"]].append(row)

    for tier in URGENCY_ORDER:
        grouped[tier].sort(
            key=lambda r: (
                0 if r["has_active_nfts"] else 1,
                -r["value_at_risk_usd"],
                r["chain"].lower(),
                r["asset"].lower(),
            )
        )

    counts = {tier: len(grouped[tier]) for tier in URGENCY_ORDER}

    # 1. Approval risk points
    approval_points = 0
    if counts["CRITICAL"] > 0:
        approval_points += 45 + min(30, (counts["CRITICAL"] - 1) * 15)
    if counts["HIGH"] > 0:
        approval_points += 22 + min(24, (counts["HIGH"] - 1) * 8)
    if counts["MID"] > 0:
        approval_points += min(25, 8 + (counts["MID"] - 1) * 3)
    if counts["LOW"] > 0:
        approval_points += min(12, 3 + (counts["LOW"] - 1))

    revocable_total = counts["CRITICAL"] + counts["HIGH"] + counts["MID"] + counts["LOW"]
    if revocable_total >= 30:
        approval_points += 15
    elif revocable_total >= 10:
        approval_points += 8

    # 2. Protocol position risk points (aligned with is-protocol-safe)
    position_points = 0
    has_non_dust_critical_position = False
    has_non_dust_high_position = False
    for idx, pos in enumerate(positions or []):
        if not isinstance(pos, dict):
            warnings.append(f"Skipped non-object position entry at index {idx}")
            continue
        tier, tier_warn = _normalize_protocol_tier(pos.get("protocol_tier"))
        if tier_warn:
            warnings.append(tier_warn)
        val = _to_float(pos.get("value_usd"), default=0.0)
        is_idle = bool(pos.get("is_idle", False))

        if tier == "CRITICAL":
            if val >= 1.0:
                position_points += 50
                has_non_dust_critical_position = True
            else:
                position_points += 5
        elif tier == "HIGH_RISK":
            if val >= 10.0:
                position_points += 30
                has_non_dust_high_position = True
            else:
                position_points += 5
        elif tier == "MID_RISK" or is_idle:
            position_points += 12 if val >= 10.0 else 2

    # 3. Extra health flags
    flags = health_flags if isinstance(health_flags, dict) else {}
    health_points = 0
    critical_health = bool(flags.get("eip7702_unexpected") or flags.get("sweeper_signs"))
    if critical_health:
        health_points += 60
    for hygiene_key in (
        "hot_wallet_overexposed",
        "deprecated_pools",
        "empty_solana_atas",
        "spam_or_poisoning",
        "bridge_or_stablecoin_risk",
    ):
        if flags.get(hygiene_key):
            health_points += 5

    raw_total = approval_points + position_points + health_points

    # Floor guards so critical/high hazards cannot hide behind low additive points
    if critical_health:
        raw_total = max(raw_total, 85)
    elif counts["CRITICAL"] > 0 or has_non_dust_critical_position:
        raw_total = max(raw_total, 80)
    elif counts["HIGH"] > 0 or has_non_dust_high_position:
        raw_total = max(raw_total, 50)

    total_score = min(100, raw_total)
    urgency_level, headline_action = _urgency_level_from_score(total_score)

    return {
        "total_score": total_score,
        "urgency_level": urgency_level,
        "headline_action": headline_action,
        "counts": counts,
        "revocable_total": revocable_total,
        "grouped_approvals": grouped,
        "score_breakdown": {
            "approvals": approval_points,
            "positions": position_points,
            "health_flags": health_points,
        },
        "warnings": warnings,
    }


def render_urgency_markdown(result: dict[str, Any], wallet_label: str | None = None) -> str:
    """Render a compact, human-readable Total Urgency header and grouped revocations table."""
    score = int(result["total_score"])
    level = str(result["urgency_level"])
    headline = str(result["headline_action"])
    counts = result["counts"]
    grouped = result["grouped_approvals"]

    lines: list[str] = []
    prefix = f"{sanitize_cell(wallet_label, max_len=48)} — " if wallet_label else ""
    lines.append(f"### {prefix}Total Urgency: {score} / 100 — {level} ({headline})")
    lines.append("")

    count_parts = [f"{counts[t]} {t}" for t in URGENCY_ORDER if counts.get(t, 0) > 0]
    if not count_parts:
        lines.append("No active approvals to revoke.")
        return "\n".join(lines) + "\n"

    lines.append(f"**Approvals ({result['revocable_total']} to revoke):** " + " · ".join(count_parts))
    lines.append("")
    lines.append("| Urgency | Action | Chain | Asset | Spender (Tier) | At Risk | Link |")
    lines.append("| :--- | :--- | :--- | :--- | :--- | :--- | :--- |")

    for tier in URGENCY_ORDER:
        for row in grouped.get(tier, []):
            tier_badge = f"**{tier}**" if tier in ("CRITICAL", "HIGH") else tier
            spender_col = f"{row['spender']} (`{row['protocol_tier']}`)"
            if tier == "SKIP":
                link_col = "Hide in wallet"
            elif row.get("revoke_url"):
                link_col = f"[Revoke]({row['revoke_url']})"
            else:
                link_col = "Revoke tool"
            lines.append(
                f"| {tier_badge} | {row['action']} | {row['chain']} | {row['asset']} "
                f"| {spender_col} | {row['at_risk_label']} | {link_col} |"
            )

    if counts.get("LOW", 0) > 0:
        lines.append("")
        lines.append(
            "*LOW approvals are lower immediate risk, but still revoke them as good practice once higher-urgency items are cleared.*"
        )
    if counts.get("SKIP", 0) > 0:
        lines.append(
            "*SKIP entries are suspected gas-drain spam tokens—do not send revoke transactions for them.*"
        )

    return "\n".join(lines) + "\n"


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Rank wallet approvals using is-protocol-safe tiers and compute a 0-100 Total Urgency Score."
    )
    parser.add_argument(
        "--input",
        dest="input_path",
        required=True,
        help="Path to JSON findings file (or '-' for stdin) with keys: approvals, positions, health_flags, wallet_label.",
    )
    parser.add_argument(
        "--format",
        choices=("markdown", "json"),
        default="markdown",
        help="Output format (default: markdown).",
    )
    args = parser.parse_args(argv)

    try:
        raw_text = sys.stdin.read() if args.input_path == "-" else Path(args.input_path).read_text(encoding="utf-8")
        payload = json.loads(raw_text)
    except (OSError, ValueError) as exc:
        print(f"Error reading input JSON: {exc}", file=sys.stderr)
        return 1

    if not isinstance(payload, dict):
        print("Error: input JSON root must be an object.", file=sys.stderr)
        return 1

    result = score_wallet_urgency(
        approvals=payload.get("approvals") or [],
        positions=payload.get("positions") or [],
        health_flags=payload.get("health_flags") or {},
    )

    if args.format == "json":
        print(json.dumps(result, indent=2))
    else:
        print(render_urgency_markdown(result, wallet_label=payload.get("wallet_label")), end="")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
