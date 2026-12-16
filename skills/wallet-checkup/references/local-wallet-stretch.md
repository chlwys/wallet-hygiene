# Optional Local Chrome Discovery and UI Assist (Opt-In Only)

This workflow is **strictly OPT-IN and OFF by default**. Do not touch local browser files or run computer control unless the user explicitly asks and approves the specific action upfront.

## Preferred Path: Ask the User First

Before inspecting any local browser directory, ask the user to copy and paste their public addresses (`0x...` or Solana base58) from their wallet extension UI. That avoids touching browser profile directories completely.

## Known Chrome Extension IDs

| Wallet Extension | Chrome Extension ID |
| :--- | :--- |
| **MetaMask** | `nkbihfbeogaeaoehlefnkodbefgpgknn` |
| **Rabby** | `acmacodkjbdgmoleebolmdjonilkdbch` |
| **Phantom** | `bfnaelmomeimhlpmgjnjophhpkkoljpa` |

## Rules for Read-Only Public Address Discovery

If the user explicitly approves reading local Chrome extension storage to extract **public addresses only**:

1. **Copy first (LevelDB locks)**: Chrome locks active LevelDB storage under `Local Extension Settings/<extension-id>/`. Copy only the target extension settings folder to a temporary read-only location before reading; never mutate live Chrome profile files.
2. **Hard-exclude all secret/vault state**:
   - **NEVER** read, parse, print, log, or copy `KeyringController`, `vault` encrypted blobs, ciphertexts, salts, IVs, seed phrases, private keys, JSON keystores, or passwords.
   - Extract only public address strings matching EVM (`0x[0-9a-fA-F]{40}`) or Solana base58 patterns, and immediately delete the temporary copy when finished.
3. **Never prompt for secrets**: Never ask the user to paste a seed phrase, private key, password, or `vault` JSON into chat.

## Rules for Computer Control / Revoke UI Assistance

If the user explicitly asks for hands-on help clicking through Revoke.cash, Famous Fox Revoker, or Sol Incinerator in their browser:

1. **Require explicit approval before opening or controlling the browser.**
2. **Skip gas-drain traps** before clicking any revoke button (never revoke unsolicited scam/airdrop tokens without verifying gas estimates).
3. **Require explicit per-transaction human approval** after reviewing the target contract, spender, and gas/simulation details.
4. **NEVER sign or auto-confirm wallet extension popups.** The human user must always inspect and click **Confirm / Sign** inside MetaMask, Rabby, Phantom, or their hardware wallet themselves.
