# Wallet Checkup Report Template

Keep the final report short, scannable, and action-first. Omit empty boilerplate, quote only sanitized asset/protocol names, and always use this exact 5-section order:

1. **Total Urgency & Verdict** (`Total Urgency: XX / 100 — CRITICAL | HIGH | MID | LOW` + 1–2 plain-English sentences)
2. **Do This First** (numbered top 1–3 concrete actions in priority order)
3. **Approvals to Revoke (Grouped Table)** — rank every approval using `is-protocol-safe` spender tiers, group strictly `CRITICAL` → `HIGH` → `MID` → `LOW` (→ `SKIP`), and return one concise Markdown table:
   - `CRITICAL` / `HIGH` → **Revoke NOW**
   - `MID` → **Revoke soon**
   - `LOW` → **Still revoke (good practice)**
   - `SKIP` → **Do NOT revoke (gas scam)**
   *(If a chain has 20+ identical zero-balance `MID`/`LOW` rows, show all `CRITICAL`/`HIGH` rows individually, group the remaining `$0` rows cleanly by tier/chain with counts, and link directly to the chain's Revoke.cash page so the table stays short.)*
4. **Where Your Money & NFTs Are** (concise table or bullet list of liquid balances, active DeFi positions with `is-protocol-safe` tiers, and NFTs/cNFTs)
5. **Extra Health Checks** (compact pass/flag checklist: EIP-7702, sweeper signs, custody tiering, deprecated pools, bridge/stablecoin risk, Solana ATA rent, spam/poisoning)

---

## Example 1: Single EVM Wallet

```markdown
## Wallet Checkup: `0x1234...abcd` (Main Hot Wallet)

### Total Urgency: 82 / 100 — CRITICAL (Act NOW)
Active NFTs are exposed to a deprecated `HIGH_RISK` marketplace contract (`Blur (old)`), plus 3 stale approvals and funds sitting in deprecated GMX V1. No EIP-7702 delegation or sweeper activity was found.

### Do This First
1. **Revoke `CRITICAL` and `HIGH` approvals NOW** using the table below (skip the unsolicited `AIRDROP-CLAIM` spam token on BNB Chain).
2. **Withdraw from GMX V1** on Arbitrum (deprecated Jul 2025) and move long-term savings to a hardware wallet or Safe multisig.
3. **Clear the remaining `MID` and `LOW` approvals** as good practice once urgent items are done.

### Approvals to Revoke (Grouped by Urgency)
**5 to revoke:** 1 CRITICAL · 2 HIGH · 1 MID · 1 LOW · 1 SKIP

| Urgency | Action | Chain | Asset | Spender (Tier) | At Risk | Link |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **CRITICAL** | Revoke NOW | Ethereum | Collection A | Blur (old) (`HIGH_RISK`) | 4 NFTs | [Revoke](https://revoke.cash/address/0x123400000000000000000000000000000000abcd?chainId=1) |
| **HIGH** | Revoke NOW | Arbitrum | USDC.E | GMX V1 (`HIGH_RISK`) | $0 | [Revoke](https://revoke.cash/address/0x123400000000000000000000000000000000abcd?chainId=42161) |
| **HIGH** | Revoke NOW | Ethereum | WETH | Old Bridge (`HIGH_RISK`) | $0 | [Revoke](https://revoke.cash/address/0x123400000000000000000000000000000000abcd?chainId=1) |
| MID | Revoke soon | Base | USDC | Permit2 (`MID_RISK`) | $0 | [Revoke](https://revoke.cash/address/0x123400000000000000000000000000000000abcd?chainId=8453) |
| LOW | Still revoke (good practice) | Ethereum | USDC | Aave V3 (`LOW_RISK`) | $0 | [Revoke](https://revoke.cash/address/0x123400000000000000000000000000000000abcd?chainId=1) |
| SKIP | Do NOT revoke (gas scam) | BNB Chain | AIRDROP-CLAIM | Unknown scam token (`UNKNOWN`) | Gas trap | Hide in wallet |

*LOW approvals are lower immediate risk, but still revoke them as good practice once higher-urgency items are cleared.*

### Where Your Money & NFTs Are
- **Portfolio views:** [DeBank](https://debank.com/profile/0x123400000000000000000000000000000000abcd) | [Zerion](https://app.zerion.io/0x123400000000000000000000000000000000abcd/overview) | [Blockscout (ETH)](https://eth.blockscout.com/address/0x123400000000000000000000000000000000abcd)
- **Active Protocols (`is-protocol-safe`):**
  - **Aave V3 (Arbitrum)** — Supply/Borrow — `LOW RISK` (`Keep`; monitor health factor).
  - **GMX V1 (Arbitrum)** — Legacy Vault — `HIGH RISK` (`Exit Urgently`; deprecated Jul 2025).
- **NFTs:** 4 verified NFTs on Ethereum; 3 spam NFTs hidden (ignore).

### Extra Health Checks
- **EIP-7702 Delegation:** Clear (`eth_getCode` = `0x`).
- **Sweeper Bot Signs:** None observed.
- **Custody Tiering:** Flagged — move long-term savings from browser hot wallet to hardware/Safe.
- **Bridge / Stablecoin Risk:** Check `stablecoins.llama.fi` and L2BEAT before holding non-canonical bridged assets.
- **Off-Chain Permits (EIP-2612):** Invisible on-chain until redeemed; rotate address if you suspect a bad signature.
```

---

## Example 2: Multi-Wallet Batch (EVM + Solana)

```markdown
## Batch Wallet Checkup (2 Wallets)

### Total Batch Urgency: 80 / 100 — CRITICAL (Act NOW)
| Wallet | Chain | Urgency Score | Status | Top Action |
| :--- | :--- | :--- | :--- | :--- |
| Solana Hot (`7xK9...mP2q`) | Solana | **80 / 100** | **CRITICAL** | Exit permanent-delegate mint, revoke 2 delegates, exit Raydium V3 |
| EVM Vault (`0x9999...eeee`) | EVM | **3 / 100** | LOW | 1 leftover `LOW` approval—still revoke as good practice |

### Do This First
1. **Act NOW on Solana Hot (`7xK9...mP2q`):** Sell/exit the Token-2022 Permanent Delegate asset, revoke active SPL delegates via [Famous Fox Revoker](https://famousfoxes.com/revoke), and exit deprecated Raydium AMM V3.
2. **Close 14 empty Solana ATAs** via [Sol Incinerator](https://sol-incinerator.com) (~0.028 SOL recoverable rent).
3. **Clean up 1 leftover `LOW` approval** on EVM Vault as good practice.

### Approvals to Revoke (Grouped by Urgency)
**4 items:** 1 CRITICAL · 1 HIGH · 1 MID · 1 LOW

| Urgency | Action | Wallet / Chain | Asset | Spender (Tier) | At Risk | Link |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **CRITICAL** | Exit / sell NOW | Solana Hot (Solana) | Mint X (Token-2022) | Permanent Delegate (`CRITICAL`) | $120 | Sell/exit (non-revocable) |
| **HIGH** | Revoke NOW | Solana Hot (Solana) | USDC ATA | Unverified Router (`HIGH_RISK`) | $0 | [Famous Fox](https://famousfoxes.com/revoke) |
| MID | Revoke soon | Solana Hot (Solana) | JUP ATA | Jupiter Router (`MID_RISK`) | $0 | [Sol Incinerator](https://sol-incinerator.com) |
| LOW | Still revoke (good practice) | EVM Vault (Ethereum) | WETH | Aave V3 (`LOW_RISK`) | $0 | [Revoke](https://revoke.cash/address/0x999900000000000000000000000000000000eeee?chainId=1) |

### Where Your Money & NFTs Are
- **EVM Vault (`0x9999...eeee`):** [DeBank](https://debank.com/profile/0x999900000000000000000000000000000000eeee) | [Zerion](https://app.zerion.io/0x999900000000000000000000000000000000eeee/overview) — Liquid ETH + stETH (`LOW RISK` — `Keep`).
- **Solana Hot (`7xK9...mP2q`):** [Jupiter Portfolio](https://jup.ag/portfolio/7xK9000000000000000000000000000000000000mP2q) | [Solscan](https://solscan.io/account/7xK9000000000000000000000000000000000000mP2q) | [Magic Eden](https://magiceden.io/u/7xK9000000000000000000000000000000000000mP2q) | [Tensor](https://www.tensor.trade/portfolio/7xK9000000000000000000000000000000000000mP2q)
  - **Raydium AMM V3** — Legacy LP — `HIGH RISK` (`Exit Urgently`; deprecated Jun 2026).
  - **Kamino Lend** — USDC Supply — `MID RISK` (`Monitor / Trim`; check upgrade authority).
  - **NFTs / cNFTs:** 4 regular NFTs, 2 legitimate cNFTs, 5 spam cNFTs (hide only).

### Extra Health Checks
- **EIP-7702 & Sweeper Signs:** Clear across both wallets.
- **Custody Tiering:** Good vault/hot separation; consider a Squads multisig if Solana holdings grow.
- **Solana ATA Rent:** 14 empty ATAs ready to close (~0.028 SOL recoverable).
- **Address Poisoning:** 1 lookalike transfer seen on EVM—always verify full addresses before sending.
```
