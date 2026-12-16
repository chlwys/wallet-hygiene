#!/usr/bin/env python3
"""Zero-dependency helper for classifying EVM/Solana wallets, building checkup URLs, and sanitizing untrusted on-chain text."""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

DEFAULT_EVM_CHAINS: tuple[int, ...] = (1, 8453, 42161, 10, 137, 56)

EVM_CHAIN_NAMES: dict[int, str] = {
    1: "Ethereum",
    8453: "Base",
    42161: "Arbitrum",
    10: "Optimism",
    137: "Polygon",
    56: "BNB Chain",
    43114: "Avalanche",
    59144: "Linea",
    534352: "Scroll",
    324: "zkSync Era",
}

_EVM_RE = re.compile(r"^0x[0-9a-fA-F]{40}$")
_SOLANA_RE = re.compile(r"^[1-9A-HJ-NP-Za-km-z]{32,44}$")
_CONTROL_RE = re.compile(r"[\x00-\x1f\x7f]")
_INVISIBLE_UNICODE_RE = re.compile(r"[\u200b-\u200f\u202a-\u202e\u2066-\u2069\ufeff]")
_URL_RE = re.compile(r"https?://[^\s<>\"')]+")


def sanitize_untrusted_text(text: str, max_len: int = 120) -> str:
    """Neutralize control chars, invisible Unicode, markdown links, and URLs from untrusted on-chain strings."""
    if not isinstance(text, str):
        text = str(text)
    if max_len <= 0:
        return ""

    cleaned = text.replace("\r", " ").replace("\n", " ").replace("\t", " ")
    cleaned = _CONTROL_RE.sub("", cleaned)
    cleaned = _INVISIBLE_UNICODE_RE.sub("", cleaned)
    cleaned = cleaned.replace("`", "").replace("[", "").replace("]", "")
    cleaned = _URL_RE.sub("[redacted-url]", cleaned)
    cleaned = re.sub(r"\s+", " ", cleaned).strip()

    if len(cleaned) > max_len:
        if max_len <= 3:
            return cleaned[:max_len]
        return cleaned[: max_len - 3].rstrip() + "..."
    return cleaned


def classify_address(raw: str) -> dict[str, str | None]:
    """Classify a raw address string as 'evm', 'solana', or 'invalid'."""
    if not isinstance(raw, str):
        return {
            "raw": raw,
            "normalized": "",
            "kind": "invalid",
            "reason": "Address must be a string",
        }

    stripped = raw.strip()
    if not stripped:
        return {
            "raw": raw,
            "normalized": "",
            "kind": "invalid",
            "reason": "Empty address",
        }

    if _EVM_RE.fullmatch(stripped):
        return {
            "raw": raw,
            "normalized": stripped,
            "kind": "evm",
            "reason": None,
        }

    if stripped.lower().startswith("0x"):
        return {
            "raw": raw,
            "normalized": stripped,
            "kind": "invalid",
            "reason": "Malformed EVM address (expected 0x followed by 40 hex characters)",
        }

    if _SOLANA_RE.fullmatch(stripped):
        return {
            "raw": raw,
            "normalized": stripped,
            "kind": "solana",
            "reason": None,
        }

    return {
        "raw": raw,
        "normalized": stripped,
        "kind": "invalid",
        "reason": "Unrecognized address format (expected 0x EVM or base58 Solana address)",
    }


def build_wallet_links(
    address: str,
    evm_chains: list[int] | tuple[int, ...] | None = None,
    label: str | None = None,
) -> dict[str, object]:
    """Build verified checkup and portfolio URLs for a single EVM or Solana wallet."""
    info = classify_address(address)
    clean_label = sanitize_untrusted_text(label, max_len=60) if label else None
    if clean_label == "":
        clean_label = None

    if info["kind"] == "invalid":
        return {
            "kind": "invalid",
            "address": info["normalized"],
            "raw": info["raw"],
            "label": clean_label,
            "reason": info["reason"],
        }

    norm = str(info["normalized"])
    if info["kind"] == "evm":
        chains = tuple(evm_chains) if evm_chains is not None else DEFAULT_EVM_CHAINS
        revoke_cash = {
            EVM_CHAIN_NAMES.get(cid, f"Chain {cid}"): f"https://revoke.cash/address/{norm}?chainId={cid}"
            for cid in chains
        }
        return {
            "kind": "evm",
            "address": norm,
            "label": clean_label,
            "chains": list(chains),
            "revoke_cash": revoke_cash,
            "debank": f"https://debank.com/profile/{norm}",
            "zerion": f"https://app.zerion.io/{norm}/overview",
            "blockscout": f"https://eth.blockscout.com/address/{norm}",
            "notes": [
                "Revoke.cash is EVM-only; inspect ERC-20, NFT setApprovalForAll, Permit2, and Delegations (EIP-7702).",
                "Never revoke obvious unsolicited scam/airdrop tokens (especially on BNB Chain) without checking gas estimates first.",
                "EIP-2612 off-chain permits stay invisible until redeemed.",
            ],
        }

    return {
        "kind": "solana",
        "address": norm,
        "label": clean_label,
        "jupiter_portfolio": f"https://jup.ag/portfolio/{norm}",
        "solscan": f"https://solscan.io/account/{norm}",
        "famous_fox_revoke": "https://famousfoxes.com/revoke",
        "sol_incinerator": "https://sol-incinerator.com",
        "magic_eden": f"https://magiceden.io/u/{norm}",
        "tensor": f"https://www.tensor.trade/portfolio/{norm}",
        "notes": [
            "Revoke.cash does not support Solana; use Famous Fox Revoker, Sol Incinerator, Solflare, or spl-token revoke.",
            "Disconnecting a dApp in Phantom/Backpack does not revoke on-chain ATA delegates.",
            "Token-2022 Permanent Delegate is mint-level and cannot be revoked by holders.",
            "Standard RPC misses compressed NFTs (cNFTs); check Magic Eden, Tensor, or Helius DAS.",
        ],
    }


def parse_address_line(line: str) -> tuple[str | None, str]:
    """Parse an optional 'label: address' or 'label,address' line, ignoring blanks and # comments."""
    if not isinstance(line, str):
        return (None, "")
    stripped = line.strip()
    if not stripped or stripped.startswith("#"):
        return (None, "")

    stripped = re.split(r"\s+#", stripped, maxsplit=1)[0].strip()
    if not stripped:
        return (None, "")

    if ":" in stripped:
        raw_label, raw_addr = stripped.split(":", 1)
    elif "," in stripped:
        raw_label, raw_addr = stripped.split(",", 1)
    else:
        return (None, stripped)

    clean_label = sanitize_untrusted_text(raw_label, max_len=60) or None
    return (clean_label, raw_addr.strip())


def process_batch(
    inputs: list[str],
    evm_chains: list[int] | tuple[int, ...] | None = None,
) -> dict[str, list[dict[str, object]]]:
    """Parse, validate, deduplicate, and build checkup links for a batch of address lines."""
    wallets: list[dict[str, object]] = []
    warnings: list[dict[str, str]] = []
    seen: set[tuple[str, str]] = set()

    for raw_line in inputs:
        label, addr = parse_address_line(raw_line)
        if not addr and label is None:
            continue
        if not addr:
            warnings.append(
                {
                    "code": "invalid_address",
                    "input": raw_line.strip(),
                    "message": "Missing address after label",
                }
            )
            continue

        info = classify_address(addr)
        kind = str(info["kind"])
        if kind == "invalid":
            warnings.append(
                {
                    "code": "invalid_address",
                    "input": raw_line.strip(),
                    "message": str(info["reason"] or "Invalid address"),
                }
            )
            continue

        norm = str(info["normalized"])
        dedup_key = (kind, norm.lower() if kind == "evm" else norm)
        if dedup_key in seen:
            warnings.append(
                {
                    "code": "duplicate_address",
                    "input": addr,
                    "kind": kind,
                    "message": f"Duplicate {kind} address skipped: {norm}",
                }
            )
            continue

        seen.add(dedup_key)
        wallets.append(build_wallet_links(norm, evm_chains=evm_chains, label=label))

    return {"wallets": wallets, "warnings": warnings}


def _parse_chains_arg(raw_chains: str | None) -> tuple[tuple[int, ...], list[dict[str, str]]]:
    """Parse comma-separated EVM chain IDs, emitting warnings instead of crashing on invalid tokens."""
    if not raw_chains:
        return DEFAULT_EVM_CHAINS, []

    chains: list[int] = []
    warnings: list[dict[str, str]] = []
    seen: set[int] = set()

    for token in raw_chains.split(","):
        part = token.strip()
        if not part:
            continue
        try:
            cid = int(part)
        except ValueError:
            warnings.append(
                {
                    "code": "invalid_chain_id",
                    "input": part,
                    "message": f"Ignored non-integer EVM chain ID: {part}",
                }
            )
            continue
        if cid <= 0:
            warnings.append(
                {
                    "code": "invalid_chain_id",
                    "input": part,
                    "message": f"Ignored non-positive EVM chain ID: {part}",
                }
            )
            continue
        if cid not in EVM_CHAIN_NAMES:
            warnings.append(
                {
                    "code": "unknown_chain_id",
                    "input": part,
                    "message": f"Unlisted EVM chain ID {cid}; using generic label",
                }
            )
        if cid not in seen:
            seen.add(cid)
            chains.append(cid)

    if not chains:
        warnings.append(
            {
                "code": "fallback_default_chains",
                "input": raw_chains,
                "message": "No valid chain IDs parsed; falling back to default EVM chains",
            }
        )
        return DEFAULT_EVM_CHAINS, warnings

    return tuple(chains), warnings


def _render_markdown(result: dict[str, list[dict[str, object]]]) -> str:
    """Format processed wallet links and warnings as concise markdown."""
    lines: list[str] = ["# Wallet Checkup Links", ""]

    for idx, wallet in enumerate(result["wallets"], start=1):
        label = wallet.get("label")
        header = f"## {idx}. {label} (`{wallet['address']}`)" if label else f"## {idx}. `{wallet['address']}`"
        lines.append(header)
        lines.append(f"- Type: `{str(wallet['kind']).upper()}`")

        if wallet["kind"] == "evm":
            lines.append("- Portfolio & Explorer:")
            lines.append(f"  - DeBank: {wallet['debank']}")
            lines.append(f"  - Zerion: {wallet['zerion']}")
            lines.append(f"  - Blockscout (ETH): {wallet['blockscout']}")
            lines.append("- Revoke.cash:")
            revoke_map = wallet["revoke_cash"]
            if isinstance(revoke_map, dict):
                for chain_name, url in revoke_map.items():
                    lines.append(f"  - {chain_name}: {url}")
        else:
            lines.append("- Portfolio & Explorer:")
            lines.append(f"  - Jupiter Portfolio: {wallet['jupiter_portfolio']}")
            lines.append(f"  - Solscan: {wallet['solscan']}")
            lines.append(f"  - Magic Eden: {wallet['magic_eden']}")
            lines.append(f"  - Tensor: {wallet['tensor']}")
            lines.append("- Approvals & Rent Cleanup:")
            lines.append(f"  - Famous Fox Revoker: {wallet['famous_fox_revoke']}")
            lines.append(f"  - Sol Incinerator: {wallet['sol_incinerator']}")

        lines.append("")

    if result["warnings"]:
        lines.append("## Warnings")
        for warn in result["warnings"]:
            lines.append(f"- [{warn.get('code', 'warning')}] {warn.get('message', '')}")
        lines.append("")

    return "\n".join(lines).rstrip() + "\n"


def main(argv: list[str] | None = None) -> int:
    """CLI entrypoint for wallet link generation and untrusted text sanitization."""
    parser = argparse.ArgumentParser(
        description="Classify EVM/Solana wallet addresses, build checkup links, and sanitize untrusted on-chain text."
    )
    parser.add_argument("addresses", nargs="*", help="Wallet addresses or 'label: address' entries.")
    parser.add_argument("--file", dest="file_path", help="Path to a text file with addresses (one per line).")
    parser.add_argument(
        "--chains",
        help="Comma-separated EVM chain IDs (default: 1,8453,42161,10,137,56).",
    )
    parser.add_argument(
        "--format",
        choices=("markdown", "json"),
        default="markdown",
        help="Output format (default: markdown).",
    )
    parser.add_argument(
        "--sanitize",
        dest="sanitize_text",
        help="Sanitize untrusted on-chain text and exit.",
    )
    args = parser.parse_args(argv)

    if args.sanitize_text is not None:
        print(sanitize_untrusted_text(args.sanitize_text))
        return 0

    raw_inputs: list[str] = list(args.addresses)
    if args.file_path:
        path = Path(args.file_path)
        try:
            file_lines = path.read_text(encoding="utf-8").splitlines()
        except OSError as exc:
            print(f"Error reading address file '{args.file_path}': {exc}", file=sys.stderr)
            return 1
        raw_inputs.extend(file_lines)

    if not raw_inputs:
        print("Error: provide at least one address, --file PATH, or --sanitize TEXT.", file=sys.stderr)
        return 1

    chains, chain_warnings = _parse_chains_arg(args.chains)
    result = process_batch(raw_inputs, evm_chains=chains)
    if chain_warnings:
        result["warnings"] = chain_warnings + result["warnings"]

    if not result["wallets"]:
        if args.format == "json":
            print(json.dumps(result, indent=2))
        else:
            for warn in result["warnings"]:
                print(f"Warning: {warn['message']}", file=sys.stderr)
        print("Error: zero valid wallet addresses found.", file=sys.stderr)
        return 1

    if args.format == "json":
        print(json.dumps(result, indent=2))
    else:
        print(_render_markdown(result), end="")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
