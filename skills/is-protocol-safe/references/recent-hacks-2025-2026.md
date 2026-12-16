# Recent Exploits & Failure Patterns (2025-2026)

Cross-check target protocols against these verified 2025-2026 incidents before rating them safe. Focus on structural root causes, not only brand names.

---

## 1. Dec 2026 Solana Multi-Hack Wave (Dec 5-14, 2026 — 5 Incidents, ~$6.5M)

Five distinct exploits struck Solana protocols and infrastructure within ~10 days:

1. **GMX (Cross-chain / Solana arbitrage timing gap)** — *Dec 5-6, 2026 | >$800K gross / ~$420K net*
   - **Root cause:** Order execution vs. cancellation timing gap across cross-chain arbitrage flows.
   - **Takeaway:** Cross-chain order routing and keeper/oracle execution windows remain fragile even in mature derivatives ecosystems.

2. **Latitude.sh (Control-plane breach)** — *Dec 7, 2026 | ~$123K across 56 Solana accounts/validators*
   - **Root cause:** Hosted server / control-plane API compromise, not a smart-contract vulnerability.
   - **Takeaway:** Smart-contract audits do not protect against hosted RPC, validator, or operational control-plane compromises.

3. **Hylo Protocol (Flash-loan exchange-rate desync)** — *Dec 11, 2026 | ~$5.19M net*
   - **Root cause:** Flash-loan exploit abusing a discrepancy between the live exchange rate and the epoch-stored `hyloSOL` exchange rate.
   - **Critical audit lesson:** This exact discrepancy had been flagged as **"Low" severity** in a July 2026 audit. Never dismiss "Low" audit findings involving dual pricing paths or epoch-lagged state.

4. **Omnipair V1** — *Dec 14, 2026 | ~$155K-$165K across 26-27 pools*
   - **Root cause:** Liquidation and pricing logic flaw across V1 pools.
   - **Takeaway:** Novel or early V1 lending/margin AMM pools carry concentrated liquidation-math risk.

5. **Lavarage** — *Dec 14, 2026 (hours after Omnipair) | ~$250K-$262K*
   - **Root cause:** SOL/USDC lending and withdrawal accounting flaw.
   - **Takeaway:** Small-TVL leveraged lending protocols often lack adversarial stress-testing on edge-case withdrawal states.

---

## 2. Major Solana Exploits (2025-2026)

- **Drift Protocol** — *Apr 1, 2026 | ~$285M*
  - **Root cause:** DPRK social engineering abusing Solana **Durable Nonces** to compromise a 2-of-5 Security Council, strip timelocks, whitelist fake collateral, and drain vaults.
  - **Takeaway:** A multisig + timelock is not immune if signers can be socially engineered into signing offline durable-nonce payloads that execute later without expiration.

- **Step Finance** — *Jan 31, 2026 | ~$30M-$40M -> permanent shutdown (Feb 2026)*
  - **Root cause:** Compromised executive endpoints led to treasury/protocol drain and full shutdown the following month.
  - **Takeaway:** Endpoint/key security of core operators is an existential risk; never ignore admin key hygiene.

- **Raydium Deprecated AMM V3** — *Jun 2026 | ~$1.34M*
  - **Root cause:** A **deprecated legacy program left live** on-chain was exploited while newer versions remained unaffected.
  - **Takeaway:** Verify the exact program ID and version holding funds; exit idle capital left in deprecated V1/V2/V3 programs immediately.

- **Loopscale** — *Apr 2025 | ~$5.8M (recovered via 10% bounty)*
  - **Root cause:** Pricing flaw in RateX Principal Token (PT) collateral valuation.
  - **Takeaway:** Yield-token / PT collateral markets require battle-tested oracle pricing and bounded LTVs.

---

## 3. Major EVM, L2, Fork, Deployment-Script & Infrastructure Exploits (2025-2026)

### Signer, Frontend, and Bridge Infrastructure
- **Bybit / Safe{Wallet}** — *Feb 21, 2025 | ~$1.4B*
  - **Root cause:** Compromised developer workstation enabled conditional malicious JavaScript injection into the AWS S3 Safe{Wallet} frontend, tricking cold multisig signers into blind-signing a malicious delegatecall/upgrade.
  - **Takeaway:** Frontend supply-chain compromises bypass hardware multisigs when signers blind-sign without independent payload verification.

- **Binance Hot Wallets (EIP-7702)** — *Oct 29-30, 2026 | multi-billion gross, ~$2.8B frozen*
  - **Root cause:** Pre-signed **EIP-7702** authorization delegations attaching sweeper contract logic to EOAs.
  - **Takeaway:** Check for unexpected EIP-7702 delegation code on EOAs and avoid pre-signing open-ended authorization payloads.

- **KelpDAO / LayerZero `rsETH` Bridge** — *Apr 18, 2026 | ~$292M*
  - **Root cause:** Cross-chain bridge relied on a **1-of-1 LayerZero DVN** configuration — a single verifier point of failure.
  - **Takeaway:** Bridge security collapses to its weakest DVN/verifier quorum. Always inspect DVN threshold counts before trusting wrapped/bridged assets.

### Fork Contagion & Custom Deployment Scripts
- **Balancer V2 Composable Stable Pools & Forks** — *Nov 3, 2025 | ~$120M-$128M (+ Berachain BEX fork ~$12.8M)*
  - **Root cause:** Compounding wei rounding-down bug across `batchSwap` hops drained Balancer V2 pools and immediately hit forks such as **Berachain BEX**.
  - **Takeaway:** Forks inherit latent upstream math flaws. "Forked from a blue-chip" does not equal `LOW RISK`.

- **USPD Stablecoin (CPIMP)** — *Sep/Dec 2025 | ~$1M*
  - **Root cause:** **CPIMP** attack front-running a non-atomic **custom deployment script's** `initialize()` call via Multicall3 while spoofing block explorer visibility.
  - **Takeaway:** Forks or deployments relying on custom deployment scripts, non-atomic proxy initialization, or modified proxy wiring are `HIGH RISK`.

- **Kinto Protocol (Arbitrum)** — *Jul 10, 2025 | ~$1.55M*
  - **Root cause:** ERC-1967 proxy/admin manipulation that bypassed standard explorer UI visibility.
  - **Takeaway:** Inspect raw storage slots (`implementation` / `admin`) on-chain rather than relying solely on block explorer UI badges.

### Deprecated Legacy Contracts Left Live
- **GMX V1** — *Jul 2025 | ~$42M (later recovered)* — Deprecated V1 contracts exploited years after V2 launched.
- **Abracadabra Cauldron V4** — *Oct 2025 | ~$1.8M* — Legacy cauldron contracts drained.
- **Takeaway:** Always verify exact contract version. Leaving funds in deprecated pools (`--deprecated` / `--idle`) is an unforced `HIGH RISK` error.

### Small-TVL Shutdowns, Empty Vaults & Custom Hooks
- **Bunni V2** — *Sep 2025 | ~$8.4M -> permanent shutdown*
- **zkLend (Starknet)** — *Feb 2025 | ~$9.5M -> permanent shutdown*
- **ResupplyFi** — *Jun 2025 | ~$9.8M* — Empty ERC-4626 vault share inflation / donation attack.
- **Cork Protocol** — *May 2025 | ~$12M* — Custom Uniswap V4 hook exploit.
- **Takeaway:** Protocols under ~$10M TVL often cannot survive a single medium exploit and fold permanently; custom Uniswap V4 hooks and newly initialized ERC-4626 vaults carry high first-depositor/accounting risk.

### Move / Sui Ecosystem Note
- **Cetus (Sui)** — *May 2025 | ~$223M* — Integer overflow in shared checked-math library. Even non-EVM / Move type-safety does not prevent arithmetic library bugs.

---

## Pattern Checklist for `is-protocol-safe`

Flag immediately when evaluating any target protocol:
1. Is the user holding funds in a **legacy/deprecated version** (Raydium V3, GMX V1, Balancer V2, old Cauldrons)? -> `HIGH RISK` / `Exit Urgently`.
2. Is the user holding **idle funds** in a protocol they no longer actively use? -> Flag `Exit Idle Funds`.
3. Is it a **fork with custom deployment scripts, custom hooks, or modified proxies/math**? -> `HIGH RISK`.
4. Is **TVL < $10M** or **age < 90 days**? -> `HIGH RISK`.
5. Is it on a **Stage-0 L2**, obscure chain, or **1-of-1 bridge DVN**? -> `HIGH RISK` (or `MID RISK` minimum on large Stage-0 L2s).
6. Does it rely on **dual live-vs-epoch pricing**, PT collateral, or unguarded empty ERC-4626 vaults, or dismiss pricing issues as "Low" audit findings? -> `HIGH RISK`.
7. Are **mutable admin/upgrade keys** un-timelocked, or are **Durable Nonces / EIP-7702 / blind-signing frontends** in play? -> `HIGH RISK` / `CRITICAL`.
