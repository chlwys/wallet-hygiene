![wallet-hygiene mascot banner](./assets/banner.jpg)

# wallet-hygiene

Read-only security checkup skills for EVM and Solana wallets. Point your coding agent at one address or a list of addresses to surface stale approvals, risky DeFi protocols, legacy pools, and custody weak spots in one short report.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="./assets/flow-dark.svg">
  <source media="(prefers-color-scheme: light)" srcset="./assets/flow-light.svg">
  <img alt="wallet-hygiene 3-step checkup flow: 01 Approvals, 02 Protocol Safety, 03 Short Report" src="./assets/flow-light.svg">
</picture>

## Install

Replace `<your-github-username>/wallet-hygiene` with your fork or published repository slug once published.

**Skills CLI (Claude Code, Codex, Antigravity, Cursor, and compatible agents):**

```bash
npx skills add <your-github-username>/wallet-hygiene
```

**Claude Code Plugin Marketplace:**

```text
/plugin marketplace add <your-github-username>/wallet-hygiene
/plugin install wallet-hygiene@wallet-hygiene
```

**Manual Copy (Antigravity, Codex, Cursor):**

```bash
git clone https://github.com/<your-github-username>/wallet-hygiene.git
cp -r wallet-hygiene/skills/wallet-checkup wallet-hygiene/skills/is-protocol-safe ~/.agents/skills/
```

For Codex, copy into `~/.codex/skills/`. For Cursor, copy into `.cursor/skills/` in your workspace.

See [QUICKSTART.md](./QUICKSTART.md) for a 60-second walkthrough.

## Skills

| Skill | Purpose | Entrypoint |
| :--- | :--- | :--- |
| `wallet-checkup` | 3-step checkup for one or more EVM and Solana addresses: approvals/delegations, protocol mapping, extra hygiene checks, and a short report with exact action links. | [`skills/wallet-checkup/SKILL.md`](./skills/wallet-checkup/SKILL.md) |
| `is-protocol-safe` | Standalone protocol safety evaluator (`LOW RISK`, `MID RISK`, `HIGH RISK`, `CRITICAL`) grounded in 2025–2026 exploit patterns. | [`skills/is-protocol-safe/SKILL.md`](./skills/is-protocol-safe/SKILL.md) |

Both skills ship optional, zero-dependency Python 3.9+ helper scripts (`skills/wallet-checkup/scripts/wallet_links.py` and `skills/is-protocol-safe/scripts/fetch_protocol_signals.py`). They run offline or fetch public protocol signals via `urllib` without API keys.

## Example Short Report

```text
Wallet Checkup Summary (Read-Only)
==================================
Checked: 2 addresses (1 EVM, 1 Solana)

1. Main EVM (0x71C7...89A3) — ACTION NEEDED
   - Approvals: 2 unlimited ERC-20 approvals idle > 180d (Old Router, Unknown Spender)
     Action: Review and revoke at https://revoke.cash/address/0x71C7...89A3?chainId=1
   - Protocols:
     * Aave V3 (Ethereum) — LOW RISK — Active lending position ($4,200)
     * Uniswap V3 LP (Arbitrum) — MID RISK — Idle range out of bounds ($610); exit idle funds
     * Legacy Vault Fork (Base) — HIGH RISK — TVL < $10M, 0 audits; withdraw immediately
   - Hygiene: No EIP-7702 delegation detected. 1 spam NFT ignored (do not interact).

2. Solana Hot (7xKX...9mPq) — REVIEW SOON
   - Delegations: 1 active SPL token delegate on USDC
     Action: Revoke via Famous Fox (https://famousfoxes.com/revoke) or `spl-token revoke`
   - Protocols:
     * Raydium V3 Legacy Pool — HIGH RISK — Deprecated legacy pool; migrate or withdraw
   - Hygiene: 14 empty token accounts (~0.028 SOL rent recoverable)
     Action: Reclaim rent at https://sol-incinerator.com

Next Steps (In Order)
1. Withdraw from Legacy Vault Fork and Raydium V3 Legacy Pool.
2. Revoke the 2 idle EVM approvals and 1 Solana SPL delegate.
3. Move long-term savings from hot wallets into a separate cold/multisig tier.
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
