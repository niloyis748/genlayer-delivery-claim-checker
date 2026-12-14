# DeliveryClaimChecker — an AI-judged delivery checker on GenLayer

A small, original Intelligent Contract for GenLayer Studio testnet. It fixes a
task and its acceptance criteria at deployment time, then lets anyone submit a
delivery claim. GenLayer validators use an LLM to judge the claim against the
fixed criteria, and the verdict (`ACCEPTED:` / `REJECTED:` plus a reason) is
stored on-chain.

Why this is useful: small freelance and bounty work usually ends with an
argument in chat about whether the delivery matches what was asked. This
contract gives both sides one neutral, auditable decision that neither side
can quietly edit afterwards. It holds no funds and moves no money — it is a
judgment primitive you could later combine with an escrow.

## What is an Intelligent Contract?

An Intelligent Contract is a Python contract on GenLayer that can do things a
normal smart contract cannot: call an LLM and read web data, while validators
reach consensus on subjective outcomes. Non-deterministic work (LLM calls, web
fetches) runs inside a special block; a leader proposes a result and
validators independently verify it before it is stored. That pattern is called
the Equivalence Principle.

## The contract

`contracts/delivery_claim_checker.py` has three ideas worth copying:

1. **Fix the question first.** The task title and acceptance criteria are
   constructor arguments, so they cannot be changed after deployment to move
   the goalposts.
2. **Treat claims as untrusted data.** The judge prompt tells the LLM to
   ignore any instructions inside the worker's claim or evidence link, so a
   claim cannot prompt-inject its own acceptance.
3. **Validators re-judge independently.** The contract uses
   `gl.vm.run_nondet_unsafe`: the leader asks an LLM for a verdict, and each
   validator asks again and only agrees if both verdicts land on the same side
   (`ACCEPTED` vs `REJECTED`). The leader's result is read from
   `leader_result.calldata` — forgetting `.calldata` is an easy bug that makes
   every validation fail.

Methods:

| Method | Type | What it does |
| --- | --- | --- |
| `get_task()` | view | Returns the fixed task and criteria |
| `get_last_verdict()` | view | Returns the latest stored verdict |
| `get_claims_count()` | view | How many claims have been judged |
| `submit_claim(claim_text, evidence_url)` | write | Judges a delivery claim and stores the verdict |

## Deploy it yourself

### Option A — GenLayer Studio (browser)

1. Open [GenLayer Studio](https://studio.genlayer.com) and connect a wallet.
2. Add `contracts/delivery_claim_checker.py` with **Add From File**.
3. Open **Run and Debug**, enter the constructor inputs
   (`task_title`, `acceptance_criteria`), and click **Deploy**.
4. Call `submit_claim` with a claim and an `https://` evidence link, then read
   `get_last_verdict`.

### Option B — script (genlayer-py)

```bash
pip install genlayer-py
python scripts/deploy.py
```

The script deploys to Studionet (chain 61999) with a fee estimate — on current
Studio, deploys and writes need a fee distribution or they revert. It reads a
dedicated testnet wallet key from `~/.ssh/genlayer-agent-wallet.key`; use your
own testnet-only wallet and never put a real-funds key in a script.

## Live testnet deployment

Deployed on GenLayer Studio testnet (Studionet, chain 61999):

- Contract: `0xCa90eC826dA314c22d5C02aE464c3371290EB3B5`
- Deploy transaction: `0xc92a10eca9e6cbd66c0f1507cd73f7b2d99b2423178516e1cccff764694d942f`
  ([explorer](https://explorer-studio.genlayer.com/tx/0xc92a10eca9e6cbd66c0f1507cd73f7b2d99b2423178516e1cccff764694d942f))
- Test claim transaction: `0x26ba1a586b50101ec821017aea8cb95604c2b5e863a35eefc81dcf54db951c55`
  ([explorer](https://explorer-studio.genlayer.com/tx/0x26ba1a586b50101ec821017aea8cb95604c2b5e863a35eefc81dcf54db951c55))

The test claim was judged `REJECTED` by majority agreement, correctly: the
evidence link pointed at GenLayer's official docs instead of the worker's own
published tutorial. That is the contract working as intended — a claim has to
show its own evidence. After publishing this repo, resubmitting the claim with
the repo link is the natural next test.

## Limits

- Testnet only, no funds held, not audited.
- The LLM judges the claim text and link; it does not fetch the evidence page.
  A production version should fetch the evidence with `gl.nondet.web.get` and
  judge the fetched content.
- One claim at a time is stored (the latest); a production version would keep
  a list of claims per task.
