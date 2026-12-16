![wallet-hygiene mascot banner](./assets/banner.jpg)

# wallet-hygiene

Read-only security checkup skills for EVM and Solana wallets. Point your coding agent at one address or a list of addresses to surface stale approvals, risky DeFi protocols, legacy pools, and custody weak spots in one short report.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="./assets/flow-dark.svg">
  <source media="(prefers-color-scheme: light)" srcset="./assets/flow-light.svg">
  <img alt="wallet-hygiene 3-step checkup flow: 01 Approvals, 02 Protocol Safety, 03 Short Report" src="./assets/flow-light.svg">
</picture>

## Install

**Skills CLI (Claude Code, Codex, Antigravity, Cursor, and compatible agents):**

```bash
npx skills add chlwys/wallet-hygiene
```

**Claude Code Plugin Marketplace:**

```text
/plugin marketplace add chlwys/wallet-hygiene
/plugin install wallet-hygiene@wallet-hygiene
```

**Manual Copy (Antigravity, Codex, Cursor):**

```bash
git clone https://github.com/chlwys/wallet-hygiene.git
cp -r wallet-hygiene/skills/wallet-checkup wallet-hygiene/skills/is-protocol-safe ~/.agents/skills/
```

For Codex, copy into `~/.codex/skills/`. For Cursor, copy into `.cursor/skills/` in your workspace.

See [QUICKSTART.md](./QUICKSTART.md) for a 60-second walkthrough.

## Skills

| Skill | Purpose | Entrypoint |
| :--- | :--- | :--- |
| `wallet-checkup` | 3-step checkup for one or more EVM and Solana addresses: ranks approvals using `is-protocol-safe` tiers, maps protocol exposure, scores total urgency (`0–100`), and returns a concise grouped action table. | [`skills/wallet-checkup/SKILL.md`](./skills/wallet-checkup/SKILL.md) |
| `is-protocol-safe` | Standalone protocol safety evaluator (`LOW RISK`, `MID RISK`, `HIGH RISK`, `CRITICAL`) grounded in 2025–2026 exploit patterns. | [`skills/is-protocol-safe/SKILL.md`](./skills/is-protocol-safe/SKILL.md) |

Both skills ship optional, zero-dependency Python 3.9+ helper scripts (`skills/wallet-checkup/scripts/wallet_links.py`, `skills/wallet-checkup/scripts/urgency_score.py`, and `skills/is-protocol-safe/scripts/fetch_protocol_signals.py`). They run offline or fetch public protocol signals via `urllib` without API keys.

## Example Short Report

```markdown
### Total Urgency: 82 / 100 — CRITICAL (Act NOW)
Checked: 2 addresses (1 EVM, 1 Solana) · No EIP-7702 delegation detected.

**Approvals (4 to revoke):** 1 CRITICAL · 1 HIGH · 1 MID · 1 LOW

| Urgency | Action | Chain | Asset | Spender (Tier) | At Risk | Link |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **CRITICAL** | Revoke NOW | Ethereum | Milady NFTs | Blur (old) (`HIGH_RISK`) | 4 NFTs | [Revoke](https://revoke.cash/address/0x71C7...89A3?chainId=1) |
| **HIGH** | Revoke NOW | Arbitrum | USDC.E | GMX V1 (`HIGH_RISK`) | $0 | [Revoke](https://revoke.cash/address/0x71C7...89A3?chainId=42161) |
| MID | Revoke soon | Solana | USDC ATA | Legacy Router (`MID_RISK`) | $0 | [Famous Fox](https://famousfoxes.com/revoke) |
| LOW | Still revoke (good practice) | Ethereum | USDC | Aave V3 (`LOW_RISK`) | $0 | [Revoke](https://revoke.cash/address/0x71C7...89A3?chainId=1) |

*LOW approvals are lower immediate risk, but still revoke them as good practice once higher-urgency items are cleared.*

**Protocols & Hygiene:**
- **Aave V3 (Ethereum):** `LOW RISK` (`Keep`) — Active lending ($4,200).
- **Uniswap V3 LP (Arbitrum):** `MID RISK` (`Exit Idle Funds`) — Out-of-range idle LP ($610).
- **Legacy Vault Fork (Base):** `HIGH RISK` (`Exit Urgently`) — TVL < $10M, 0 audits.
- **Solana Hot (`7xKX...9mPq`):** 14 empty ATAs (~0.028 SOL rent) — [Sol Incinerator](https://sol-incinerator.com).
```

## Safety Guarantees

- **Read-only by default.** Neither skill crafts, signs, or broadcasts transactions unless you explicitly ask and confirm each transaction individually.
- **No seed phrases or vaults.** Never paste seed phrases, private keys, or wallet passwords. The skills never inspect wallet vault files.
- **Browser lookup is off by default.** Optional local Chrome inspection (reading public addresses from MetaMask, Rabby, or Phantom extensions) or computer control is strictly disabled unless you explicitly request and approve it first.
- **Prompt-injection defense.** All on-chain token names, NFT metadata, transaction memos, and protocol pages are treated as untrusted data and sanitized before rendering.
- **No dead portfolio links.** EVM checks use Revoke.cash, DeBank, Zerion, and Blockscout. Solana checks use Jupiter Portfolio, Solscan, Helius DAS, Famous Fox, Sol Incinerator, and `spl-token revoke`. Deprecated `zapper.xyz` and `step.finance` (shut down in 2026) are never emitted.

## Testing & Contributing

Run the offline test suite from the repository root (Python 3.9+, zero third-party dependencies):

```bash
python3 -m unittest discover -s tests -v
```

See [AGENTS.md](./AGENTS.md) for the repository layout, skill routing rules, and security boundaries.

## License

[MIT](./LICENSE)
