#!/usr/bin/env python3
"""Fetch and evaluate DeFi protocol safety signals using public keyless APIs."""

from __future__ import annotations

import argparse
import datetime
import json
import re
import sys
import time
import unicodedata
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path
from typing import Any

DEFILLAMA_PROTOCOL_URL = "https://api.llama.fi/protocol/{slug}"
L2BEAT_SCALING_SUMMARY_URL = "https://l2beat.com/api/scaling/summary"
IMMUNEFI_BOUNTIES_URL = "https://immunefi.com/public-api/bounties.json"
RUGCHECK_REPORT_URL = "https://api.rugcheck.xyz/v1/tokens/{mint}/report"

USER_AGENT = "wallet-hygiene-is-protocol-safe/1.0"

BLUECHIP_TVL_USD = 500_000_000.0
MID_TVL_USD = 10_000_000.0
STAGE0_HIGH_RISK_TVL_USD = 100_000_000.0
BLUECHIP_AGE_DAYS = 730
MIN_MATURE_AGE_DAYS = 90

MID_RISK_CATEGORIES = frozenset({
    "dexes",
    "dex",
    "dexs",
    "yield",
    "yield aggregator",
    "derivatives",
    "perps",
    "bridge",
    "cross chain",
    "leveraged farming",
    "cdp",
    "algo-stables",
})

_META_CHAIN_SUFFIXES = ("-borrowed", "-staking", "-pool2", "-vesting")
_META_CHAIN_KEYS = frozenset({"borrowed", "staking", "pool2", "vesting"})

_ZERO_WIDTH_AND_BIDI = frozenset({
    "\u061c",
    "\u180e",
    "\u200b",
    "\u200c",
    "\u200d",
    "\u200e",
    "\u200f",
    "\u202a",
    "\u202b",
    "\u202c",
    "\u202d",
    "\u202e",
    "\u2060",
    "\u2066",
    "\u2067",
    "\u2068",
    "\u2069",
    "\ufeff",
})

_URL_RE = re.compile(r"(?:https?://|www\.)[^\s)\]>\"'`]+", re.IGNORECASE)
_INJECTION_PUNCT_RE = re.compile(r"[`\[\]{}<>]")
_WHITESPACE_RE = re.compile(r"\s+")
_DEAD_HALLMARK_RE = re.compile(
    r"\b(rugged|rug\s+pull|exit\s+scam|shut\s*down|shutdown|defunct|insolvent)\b",
    re.IGNORECASE,
)


def sanitize_text(text: str, max_len: int = 140) -> str:
    """Strip control/zero-width/bidi chars, redact URLs, remove brackets/backticks, and truncate."""
    if text is None:
        return ""
    if not isinstance(text, str):
        text = str(text)

    chars: list[str] = []
    for ch in text:
        if ch in ("\r", "\n", "\t"):
            chars.append(" ")
            continue
        if ch in _ZERO_WIDTH_AND_BIDI:
            continue
        if unicodedata.category(ch) in ("Cc", "Cf"):
            continue
        chars.append(ch)

    cleaned = "".join(chars)
    cleaned = _URL_RE.sub("REDACTED_URL", cleaned)
    cleaned = _INJECTION_PUNCT_RE.sub("", cleaned)
    cleaned = _WHITESPACE_RE.sub(" ", cleaned).strip()

    if max_len <= 0:
        return ""
    if len(cleaned) > max_len:
        if max_len <= 3:
            return cleaned[:max_len]
        return cleaned[: max_len - 3].rstrip() + "..."
    return cleaned


def _to_float(value: Any) -> float | None:
    if isinstance(value, bool) or value is None:
        return None
    if isinstance(value, (int, float)):
        return float(value)
    if isinstance(value, str):
        try:
            return float(value.strip())
        except ValueError:
            return None
    return None


def _to_int(value: Any) -> int | None:
    if isinstance(value, bool) or value is None:
        return None
    if isinstance(value, int):
        return value
    if isinstance(value, float):
        return int(value)
    if isinstance(value, str):
        stripped = value.strip()
        if stripped.isdigit():
            return int(stripped)
        try:
            return int(float(stripped))
        except ValueError:
            return None
    return None


def _to_unix_seconds(value: Any) -> float | None:
    num = _to_float(value)
    if num is None or num <= 0:
        return None
    if num > 1e12:
        return num / 1000.0
    return num


def _sanitize_str_list(values: Any, max_items: int = 20, max_len: int = 80) -> list[str]:
    if isinstance(values, str):
        values = [values]
    if not isinstance(values, list):
        return []
    result: list[str] = []
    for item in values:
        cleaned = sanitize_text(str(item), max_len=max_len) if item is not None else ""
        if cleaned:
            result.append(cleaned)
        if len(result) >= max_items:
            break
    return result


def evaluate_protocol_signals(signals: dict) -> dict:
    """Deterministically score normalized protocol signals into a risk tier and action."""
    tvl_usd = _to_float(signals.get("tvl_usd"))
    change_7d_pct = _to_float(signals.get("change_7d_pct"))
    age_days = _to_int(signals.get("age_days"))
    category = sanitize_text(str(signals.get("category") or ""), max_len=60)
    category_norm = category.lower()
    forked_from = _sanitize_str_list(signals.get("forked_from"))
    audits_count = _to_int(signals.get("audits_count"))
    l2_stage = sanitize_text(str(signals.get("l2_stage") or ""), max_len=40)
    l2_stage_norm = l2_stage.lower()
    bounty_max_usd = _to_float(signals.get("bounty_max_usd"))

    is_dead_or_exploited = bool(signals.get("is_dead_or_exploited"))
    is_deprecated_version = bool(signals.get("is_deprecated_version"))
    is_idle_position = bool(signals.get("is_idle_position"))
    custom_deployment_fork = bool(signals.get("custom_deployment_fork"))
    mutable_admin_no_timelock = bool(signals.get("mutable_admin_no_timelock"))
    solana_upgradeable = signals.get("solana_upgradeable")
    if not isinstance(solana_upgradeable, bool):
        solana_upgradeable = None

    strengths: list[str] = []
    caution_flags: list[str] = []
    red_flags: list[str] = []

    # Strengths
    if tvl_usd is not None and tvl_usd >= BLUECHIP_TVL_USD:
        strengths.append(f"Large TVL (${tvl_usd:,.0f})")
    if age_days is not None and age_days >= BLUECHIP_AGE_DAYS:
        strengths.append(f"Long operating history ({age_days} days)")
    if audits_count is not None and audits_count > 0:
        strengths.append(f"{audits_count} public audit(s) listed")
    if bounty_max_usd is not None and bounty_max_usd > 0:
        strengths.append(f"Active bug bounty up to ${bounty_max_usd:,.0f}")
    if l2_stage_norm in {"stage 1", "stage 2"}:
        strengths.append(f"L2BEAT {l2_stage} rollup maturity")
    if solana_upgradeable is False:
        strengths.append("Immutable Solana program (upgrade authority: none)")

    # Critical / Red flags
    if is_dead_or_exploited:
        red_flags.append("Protocol is flagged as dead, shut down, rugged, or actively exploited")
    if tvl_usd is not None and tvl_usd < MID_TVL_USD:
        red_flags.append(f"Small protocol TVL (${tvl_usd:,.0f} < $10M threshold)")
    if age_days is not None and age_days < MIN_MATURE_AGE_DAYS:
        red_flags.append(f"Very new deployment ({age_days} days < 90 days)")
    if is_deprecated_version:
        red_flags.append("Deprecated legacy contract/version left live")
    if custom_deployment_fork:
        red_flags.append("Fork with custom deployment scripts or modified math/proxy wiring")
    if mutable_admin_no_timelock:
        red_flags.append("Mutable admin or upgrade keys without timelock protection")
    if audits_count is not None and audits_count <= 0:
        red_flags.append("Zero public audits listed")
    if change_7d_pct is not None and change_7d_pct <= -35.0:
        red_flags.append(f"Severe 7-day TVL flight ({change_7d_pct:.1f}%)")
    if l2_stage_norm in {"stage 0", "stage0"} and (
        tvl_usd is None or tvl_usd < STAGE0_HIGH_RISK_TVL_USD
    ):
        red_flags.append("Stage-0 L2 deployment with missing or <$100M TVL")

    # Caution flags
    if tvl_usd is not None and MID_TVL_USD <= tvl_usd < BLUECHIP_TVL_USD:
        caution_flags.append(f"Mid-sized TVL (${tvl_usd:,.0f} < $500M blue-chip threshold)")
    if age_days is not None and MIN_MATURE_AGE_DAYS <= age_days < BLUECHIP_AGE_DAYS:
        caution_flags.append(f"Moderate track record ({age_days} days < 730 days)")
    if forked_from:
        caution_flags.append(
            f"Forked codebase ({', '.join(forked_from[:3])}); inherits upstream math risks"
        )
    if category_norm in MID_RISK_CATEGORIES:
        caution_flags.append(
            f"Higher-complexity category ({category}); requires active monitoring"
        )
    if is_idle_position:
        caution_flags.append(
            "Idle historical position; exit unused funds instead of leaving them in old pools"
        )
    if (
        l2_stage_norm in {"stage 0", "stage0"}
        and tvl_usd is not None
        and tvl_usd >= STAGE0_HIGH_RISK_TVL_USD
    ):
        caution_flags.append("Deployed on a Stage-0 L2 rollup (centralized upgrade/escape risks)")
    if solana_upgradeable is True:
        caution_flags.append("Solana program has mutable upgrade authority (not immutable)")
    if change_7d_pct is not None and -35.0 < change_7d_pct <= -15.0:
        caution_flags.append(f"Notable 7-day TVL outflow ({change_7d_pct:.1f}%)")
    if tvl_usd is None:
        caution_flags.append("Missing live TVL metric; cannot verify protocol scale")
    if age_days is None:
        caution_flags.append("Missing protocol age metric; cannot verify long-term track record")

    # Tier & action assignment
    if is_dead_or_exploited:
        preliminary_tier = "CRITICAL"
        recommended_action = "Exit immediately / treat as compromised"
    elif red_flags:
        preliminary_tier = "HIGH_RISK"
        recommended_action = (
            "Exit urgently / withdraw idle funds"
            if is_idle_position
            else "Exit urgently / avoid new deposits"
        )
    elif (
        caution_flags
        or tvl_usd is None
        or age_days is None
        or tvl_usd < BLUECHIP_TVL_USD
        or age_days < BLUECHIP_AGE_DAYS
        or is_idle_position
    ):
        preliminary_tier = "MID_RISK"
        recommended_action = (
            "Exit idle funds (do not leave unused capital in old pools)"
            if is_idle_position
            else "Monitor / trim exposure"
        )
    else:
        preliminary_tier = "LOW_RISK"
        recommended_action = "Keep (established active protocol)"

    return {
        "preliminary_tier": preliminary_tier,
        "recommended_action": recommended_action,
        "strengths": strengths,
        "caution_flags": caution_flags,
        "red_flags": red_flags,
    }


def _extract_tvl_series(raw_tvl: Any) -> tuple[float | None, float | None, float | None]:
    """Extract (latest_tvl, earliest_ts, computed_change_7d_pct) from a DeFiLlama tvl series."""
    if not isinstance(raw_tvl, list):
        return None, None, None

    points: list[tuple[float, float]] = []
    for entry in raw_tvl:
        if not isinstance(entry, dict):
            continue
        ts = _to_unix_seconds(entry.get("date"))
        val = _to_float(entry.get("totalLiquidityUSD"))
        if ts is not None and val is not None:
            points.append((ts, val))

    if not points:
        return None, None, None

    points.sort(key=lambda item: item[0])
    earliest_ts = points[0][0]
    latest_ts, latest_tvl = points[-1]

    target_ts = latest_ts - 7 * 86400
    best_prev: tuple[float, float] | None = None
    best_dist = float("inf")
    for ts, val in points[:-1]:
        if latest_ts - 9 * 86400 <= ts <= latest_ts - 5 * 86400:
            dist = abs(ts - target_ts)
            if dist < best_dist:
                best_dist = dist
                best_prev = (ts, val)

    change_7d_pct: float | None = None
    if best_prev is not None and best_prev[1] > 0:
        change_7d_pct = round(((latest_tvl - best_prev[1]) / best_prev[1]) * 100.0, 2)

    return latest_tvl, earliest_ts, change_7d_pct


def _sum_chain_tvls(current_chain_tvls: Any) -> tuple[float | None, list[str]]:
    if not isinstance(current_chain_tvls, dict):
        return None, []
    total = 0.0
    found_numeric = False
    chains: list[str] = []
    for key, val in current_chain_tvls.items():
        if not isinstance(key, str):
            continue
        key_lower = key.lower()
        if key_lower in _META_CHAIN_KEYS or key_lower.endswith(_META_CHAIN_SUFFIXES):
            continue
        num = _to_float(val)
        if num is not None:
            total += num
            found_numeric = True
        cleaned_chain = sanitize_text(key, max_len=40)
        if cleaned_chain:
            chains.append(cleaned_chain)
    return (total if found_numeric else None), chains


def _normalize_hallmarks(raw_hallmarks: Any) -> list[str]:
    if not isinstance(raw_hallmarks, list):
        return []
    result: list[str] = []
    for item in raw_hallmarks:
        if isinstance(item, (list, tuple)) and len(item) >= 2:
            ts = _to_unix_seconds(item[0])
            desc = sanitize_text(str(item[1]), max_len=110)
            if desc:
                if ts is not None:
                    dt = datetime.datetime.fromtimestamp(ts, tz=datetime.timezone.utc)
                    result.append(f"{dt.strftime('%Y-%m-%d')}: {desc}")
                else:
                    result.append(desc)
        elif isinstance(item, str):
            desc = sanitize_text(item, max_len=120)
            if desc:
                result.append(desc)
    return result


def normalize_defillama_payload(
    payload: dict,
    *,
    is_idle: bool = False,
    is_deprecated: bool = False,
) -> dict:
    """Convert raw DeFiLlama /protocol/{slug} JSON into normalized protocol signals."""
    name = sanitize_text(str(payload.get("name") or payload.get("slug") or ""), max_len=80) or None
    slug = sanitize_text(str(payload.get("slug") or payload.get("id") or ""), max_len=80).lower() or None

    tvl_usd: float | None = None
    earliest_tvl_ts: float | None = None
    computed_7d: float | None = None

    raw_tvl = payload.get("tvl")
    if isinstance(raw_tvl, list):
        tvl_usd, earliest_tvl_ts, computed_7d = _extract_tvl_series(raw_tvl)
    else:
        tvl_usd = _to_float(raw_tvl)

    chain_tvl_sum, inferred_chains = _sum_chain_tvls(payload.get("currentChainTvls"))
    if tvl_usd is None and chain_tvl_sum is not None:
        tvl_usd = chain_tvl_sum

    change_7d_pct = _to_float(payload.get("change_7d"))
    if change_7d_pct is None:
        change_7d_pct = _to_float(payload.get("change_7d_pct"))
    if change_7d_pct is None:
        change_7d_pct = computed_7d

    listed_at = _to_unix_seconds(payload.get("listedAt"))
    start_ts: float | None = None
    if listed_at is not None and earliest_tvl_ts is not None:
        start_ts = min(listed_at, earliest_tvl_ts)
    elif listed_at is not None:
        start_ts = listed_at
    elif earliest_tvl_ts is not None:
        start_ts = earliest_tvl_ts

    age_days: int | None = None
    if start_ts is not None:
        age_days = max(0, int((time.time() - start_ts) // 86400))

    category = sanitize_text(str(payload.get("category") or ""), max_len=60) or None
    chains = _sanitize_str_list(payload.get("chains"), max_items=30, max_len=40)
    if not chains and inferred_chains:
        chains = inferred_chains[:30]

    forked_from = _sanitize_str_list(
        payload.get("forkedFrom") if payload.get("forkedFrom") is not None else payload.get("forked_from"),
        max_items=10,
        max_len=60,
    )

    audits_count = _to_int(payload.get("audits"))
    audit_links = payload.get("audit_links")
    if isinstance(audit_links, list) and len(audit_links) > 0:
        if audits_count is None or audits_count == 0:
            audits_count = len(audit_links)

    oracles = _sanitize_str_list(
        payload.get("oracles") if payload.get("oracles") is not None else payload.get("oracle"),
        max_items=10,
        max_len=50,
    )

    hallmarks = _normalize_hallmarks(payload.get("hallmarks"))
    is_dead_or_exploited = bool(
        payload.get("dead")
        or payload.get("rugged")
        or payload.get("isDead")
        or payload.get("is_dead_or_exploited")
        or (category and category.lower() == "dead")
        or any(_DEAD_HALLMARK_RE.search(item) for item in hallmarks)
    )

    solana_upgradeable = payload.get("solana_upgradeable")
    if not isinstance(solana_upgradeable, bool):
        solana_upgradeable = None

    return {
        "name": name,
        "slug": slug,
        "tvl_usd": tvl_usd,
        "change_7d_pct": change_7d_pct,
        "age_days": age_days,
        "category": category,
        "chains": chains,
        "forked_from": forked_from,
        "audits_count": audits_count,
        "oracles": oracles,
        "l2_stage": sanitize_text(str(payload.get("l2_stage") or ""), max_len=40) or None,
        "bounty_max_usd": _to_float(payload.get("bounty_max_usd")),
        "hallmarks": hallmarks,
        "is_dead_or_exploited": is_dead_or_exploited,
        "is_deprecated_version": bool(is_deprecated or payload.get("is_deprecated_version")),
        "is_idle_position": bool(is_idle or payload.get("is_idle_position")),
        "custom_deployment_fork": bool(payload.get("custom_deployment_fork", False)),
        "mutable_admin_no_timelock": bool(payload.get("mutable_admin_no_timelock", False)),
        "solana_upgradeable": solana_upgradeable,
    }


def fetch_json(url: str, timeout: float = 10.0) -> tuple[dict | list | None, str | None]:
    """Fetch JSON over HTTP(S) without raising network or parse exceptions."""
    parsed = urllib.parse.urlparse(url)
    host = parsed.netloc or "unknown-host"
    req = urllib.request.Request(
        url,
        headers={
            "Accept": "application/json",
            "User-Agent": USER_AGENT,
        },
    )
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            raw = resp.read().decode("utf-8", errors="replace")
    except urllib.error.HTTPError as exc:
        return None, f"{host} returned HTTP {exc.code}"
    except (urllib.error.URLError, TimeoutError, OSError) as exc:
        reason = sanitize_text(str(getattr(exc, "reason", exc)), max_len=100)
        return None, f"{host} request failed: {reason}"
    except Exception as exc:  # noqa: BLE001 - network wrapper must degrade to warning
        return None, f"{host} unexpected error: {sanitize_text(str(exc), max_len=100)}"

    try:
        data = json.loads(raw)
    except ValueError as exc:
        return None, f"{host} returned invalid JSON: {sanitize_text(str(exc), max_len=80)}"

    if not isinstance(data, (dict, list)):
        return None, f"{host} returned unexpected JSON root type"
    return data, None


def _match_l2beat_stage(l2beat_data: dict | list, chain: str) -> str | None:
    target = chain.strip().lower()
    if not target:
        return None

    projects_raw: Any = l2beat_data
    if isinstance(l2beat_data, dict):
        data_node = l2beat_data.get("data")
        if isinstance(data_node, dict) and "projects" in data_node:
            projects_raw = data_node.get("projects")
        elif "projects" in l2beat_data:
            projects_raw = l2beat_data.get("projects")

    items: list[dict] = []
    if isinstance(projects_raw, dict):
        items = [val for val in projects_raw.values() if isinstance(val, dict)]
    elif isinstance(projects_raw, list):
        items = [val for val in projects_raw if isinstance(val, dict)]

    for project in items:
        candidates = {
            str(project.get("id") or "").strip().lower(),
            str(project.get("slug") or "").strip().lower(),
            str(project.get("name") or "").strip().lower(),
        }
        if target in candidates:
            stage_val = project.get("stage")
            if isinstance(stage_val, dict):
                stage_val = stage_val.get("stage")
            if isinstance(stage_val, str) and stage_val.strip():
                return sanitize_text(stage_val, max_len=40)
    return None


def _match_immunefi_bounty(bounties: dict | list, slug: str, name: str | None) -> float | None:
    if not isinstance(bounties, list):
        return None
    targets = {slug.strip().lower()}
    if name:
        targets.add(name.strip().lower())

    for entry in bounties:
        if not isinstance(entry, dict):
            continue
        entry_keys = {
            str(entry.get("slug") or "").strip().lower(),
            str(entry.get("id") or "").strip().lower(),
            str(entry.get("project") or "").strip().lower(),
        }
        if targets & entry_keys:
            for key in ("maximum_reward", "maxBounty", "max_bounty"):
                val = _to_float(entry.get(key))
                if val is not None and val > 0:
                    return val
    return None


def _inspect_rugcheck_report(report: dict) -> tuple[bool, list[str]]:
    """Extract critical compromise indicators and sanitized risk notes from RugCheck."""
    if not isinstance(report, dict):
        return False, []

    is_compromised = bool(report.get("rugged"))
    notes: list[str] = []

    if report.get("freezeAuthority"):
        notes.append("RugCheck: active freezeAuthority on mint")
    if report.get("mintAuthority"):
        notes.append("RugCheck: active mintAuthority on mint")

    risks = report.get("risks")
    if isinstance(risks, list):
        for risk in risks[:10]:
            if not isinstance(risk, dict):
                continue
            name = sanitize_text(str(risk.get("name") or ""), max_len=60)
            level = sanitize_text(str(risk.get("level") or ""), max_len=20).lower()
            desc = sanitize_text(str(risk.get("description") or ""), max_len=90)
            label = f"RugCheck ({level or 'info'}): {name or desc}"
            if name or desc:
                notes.append(label)
            combined = f"{name} {desc}".lower()
            if "permanent delegate" in combined or "honeypot" in combined or level == "critical":
                is_compromised = True

    return is_compromised, notes


def fetch_protocol_report(
    slug: str,
    chain: str | None = None,
    solana_mint: str | None = None,
    is_idle: bool = False,
    is_deprecated: bool = False,
) -> dict:
    """Fetch public protocol signals, handle failures as warnings, and return evaluation."""
    warnings: list[str] = []
    sources: list[str] = []

    safe_slug = sanitize_text(slug, max_len=80).lower()
    llama_url = DEFILLAMA_PROTOCOL_URL.format(slug=urllib.parse.quote(safe_slug, safe=""))
    llama_data, llama_warn = fetch_json(llama_url)
    if llama_warn:
        warnings.append(f"DeFiLlama: {llama_warn}")
    elif isinstance(llama_data, dict):
        sources.append("DeFiLlama")

    if isinstance(llama_data, dict):
        signals = normalize_defillama_payload(
            llama_data,
            is_idle=is_idle,
            is_deprecated=is_deprecated,
        )
    else:
        signals = {
            "name": safe_slug or None,
            "slug": safe_slug or None,
            "tvl_usd": None,
            "change_7d_pct": None,
            "age_days": None,
            "category": None,
            "chains": [sanitize_text(chain, max_len=40)] if chain else [],
            "forked_from": [],
            "audits_count": None,
            "oracles": [],
            "l2_stage": None,
            "bounty_max_usd": None,
            "hallmarks": [],
            "is_dead_or_exploited": False,
            "is_deprecated_version": bool(is_deprecated),
            "is_idle_position": bool(is_idle),
            "custom_deployment_fork": False,
            "mutable_admin_no_timelock": False,
            "solana_upgradeable": None,
        }

    if chain:
        l2_data, l2_warn = fetch_json(L2BEAT_SCALING_SUMMARY_URL)
        if l2_warn:
            warnings.append(f"L2BEAT: {l2_warn}")
        elif l2_data is not None:
            sources.append("L2BEAT")
            stage = _match_l2beat_stage(l2_data, chain)
            if stage:
                signals["l2_stage"] = stage

    bounty_data, bounty_warn = fetch_json(IMMUNEFI_BOUNTIES_URL)
    if bounty_warn:
        warnings.append(f"Immunefi: {bounty_warn}")
    elif bounty_data is not None:
        sources.append("Immunefi")
        bounty = _match_immunefi_bounty(bounty_data, safe_slug, signals.get("name"))
        if bounty is not None:
            signals["bounty_max_usd"] = bounty

    if solana_mint:
        mint_clean = sanitize_text(solana_mint, max_len=64)
        rug_url = RUGCHECK_REPORT_URL.format(mint=urllib.parse.quote(mint_clean, safe=""))
        rug_data, rug_warn = fetch_json(rug_url)
        if rug_warn:
            warnings.append(f"RugCheck: {rug_warn}")
        elif isinstance(rug_data, dict):
            sources.append("RugCheck")
            is_compromised, rug_notes = _inspect_rugcheck_report(rug_data)
            if is_compromised:
                signals["is_dead_or_exploited"] = True
            if rug_notes:
                signals["hallmarks"] = list(signals.get("hallmarks", [])) + rug_notes

    evaluation = evaluate_protocol_signals(signals)

    return {
        "slug": safe_slug,
        "chain": sanitize_text(chain, max_len=40) if chain else None,
        "solana_mint": sanitize_text(solana_mint, max_len=64) if solana_mint else None,
        "signals": signals,
        "evaluation": evaluation,
        "sources": sources,
        "warnings": warnings,
    }


def _load_offline_report(
    offline_path: Path,
    slug: str,
    chain: str | None,
    solana_mint: str | None,
    is_idle: bool,
    is_deprecated: bool,
) -> dict:
    raw_data = json.loads(offline_path.read_text(encoding="utf-8"))
    if not isinstance(raw_data, dict):
        raise ValueError("Offline JSON root must be an object")

    if "tvl_usd" in raw_data or "is_dead_or_exploited" in raw_data:
        signals = dict(raw_data)
        signals.setdefault("slug", sanitize_text(slug, max_len=80).lower() or None)
        signals.setdefault("name", signals.get("slug"))
        if is_idle:
            signals["is_idle_position"] = True
        if is_deprecated:
            signals["is_deprecated_version"] = True
        source_label = "OfflineSignalsJSON"
    else:
        signals = normalize_defillama_payload(
            raw_data,
            is_idle=is_idle,
            is_deprecated=is_deprecated,
        )
        source_label = "OfflineDeFiLlamaJSON"

    evaluation = evaluate_protocol_signals(signals)
    return {
        "slug": signals.get("slug") or sanitize_text(slug, max_len=80).lower(),
        "chain": sanitize_text(chain, max_len=40) if chain else None,
        "solana_mint": sanitize_text(solana_mint, max_len=64) if solana_mint else None,
        "signals": signals,
        "evaluation": evaluation,
        "sources": [source_label],
        "warnings": [],
    }


def format_markdown_report(report: dict) -> str:
    """Format a report as the concise 5-line verdict block."""
    signals = report.get("signals", {})
    evaluation = report.get("evaluation", {})

    name = signals.get("name") or report.get("slug") or "Unknown"
    chain = report.get("chain") or (", ".join(signals.get("chains") or []) or "Unknown chain")
    tier = str(evaluation.get("preliminary_tier", "MID_RISK")).replace("_", " ")
    if tier == "CRITICAL":
        tier = "CRITICAL / DO NOT USE"
    action = evaluation.get("recommended_action", "Monitor / trim exposure")

    tvl = signals.get("tvl_usd")
    age = signals.get("age_days")
    tvl_str = f"${tvl:,.0f}" if isinstance(tvl, (int, float)) else "TVL unknown"
    age_str = f"{age}d old" if isinstance(age, int) else "age unknown"
    strengths = "; ".join(evaluation.get("strengths") or []) or "No strong blue-chip signals"
    cautions = "; ".join(evaluation.get("caution_flags") or [])
    why_parts = [f"{tvl_str}, {age_str}", strengths]
    if cautions:
        why_parts.append(f"Cautions: {cautions}")

    red_flags = ", ".join(evaluation.get("red_flags") or []) or "None observed"
    sources = ", ".join(report.get("sources") or []) or "None (offline/unlisted)"

    lines = [
        f"Verdict: {tier} — {name} ({chain})",
        f"Action: {action}",
        f"Why: {'. '.join(why_parts)}",
        f"Red Flags: {red_flags}",
        f"Sources: {sources}",
    ]
    warnings = report.get("warnings") or []
    if warnings:
        lines.append(f"Warnings: {'; '.join(warnings)}")
    return "\n".join(lines)


def _build_arg_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Fetch and evaluate DeFi protocol safety signals.",
    )
    parser.add_argument("slug", help="DeFiLlama protocol slug (e.g. aave-v3, kamino-lend)")
    parser.add_argument("--chain", default=None, help="Target chain/L2 name for L2BEAT lookup")
    parser.add_argument("--solana-mint", default=None, help="Solana token mint for RugCheck lookup")
    parser.add_argument(
        "--idle",
        action="store_true",
        help="Flag as an idle historical position no longer actively managed",
    )
    parser.add_argument(
        "--deprecated",
        action="store_true",
        help="Flag as a deprecated legacy version left live",
    )
    parser.add_argument(
        "--offline-json",
        default=None,
        help="Path to offline DeFiLlama or normalized signals JSON file",
    )
    parser.add_argument(
        "--format",
        choices=("json", "markdown"),
        default="json",
        help="Output format (default: json)",
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = _build_arg_parser()
    args = parser.parse_args(argv)

    if args.offline_json:
        offline_path = Path(args.offline_json)
        try:
            report = _load_offline_report(
                offline_path=offline_path,
                slug=args.slug,
                chain=args.chain,
                solana_mint=args.solana_mint,
                is_idle=args.idle,
                is_deprecated=args.deprecated,
            )
        except (OSError, ValueError) as exc:
            print(f"Error reading --offline-json: {exc}", file=sys.stderr)
            return 2
    else:
        report = fetch_protocol_report(
            slug=args.slug,
            chain=args.chain,
            solana_mint=args.solana_mint,
            is_idle=args.idle,
            is_deprecated=args.deprecated,
        )

    if args.format == "markdown":
        print(format_markdown_report(report))
    else:
        print(json.dumps(report, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
