<template>
  <div class="borrow">
    <div class="hero">
      <h1>Borrow SOL against anything.</h1>
      <p>Pledge a memecoin or tokenized stock. Get SOL in seconds. Repay and build credit.</p>
    </div>

    <div class="panel">
      <div class="form-row">
        <select v-model="asset" class="inp" @change="quoteResult = null">
          <option v-for="a in assets" :key="a.asset" :value="a.asset">{{ a.asset }} · {{ a.tier }} · {{ Math.round(a.max_ltv*100) }}% LTV</option>
        </select>
        <input v-model="amount" class="inp" placeholder="collateral amount" />
        <button class="btn" @click="getQuote" :disabled="quoting">{{ quoting ? "..." : "Quote" }}</button>
      </div>

      <div v-if="quoteResult" class="quote">
        <div class="q-big">
          <span class="q-out">{{ quoteResult.sol_out.toFixed(4) }} SOL</span>
          <span class="q-label">you borrow</span>
        </div>
        <div class="q-rows">
          <div class="qr"><span class="ql">LTV</span><span class="qv">{{ (quoteResult.effective_ltv*100).toFixed(0) }}%</span></div>
          <div class="qr"><span class="ql">APR</span><span class="qv">{{ (quoteResult.apr*100).toFixed(1) }}%</span></div>
          <div class="qr"><span class="ql">Tier</span><span class="qv">{{ quoteResult.tier }}</span></div>
          <div class="qr"><span class="ql">Liq price</span><span class="qv down">${{ quoteResult.liquidation_price_usd.toFixed(4) }}</span></div>
        </div>
        <button class="btn btn-accent" @click="confirm" :disabled="opening">{{ opening ? "Opening..." : "Confirm & borrow" }}</button>
        <span v-if="msg" class="msg" :class="msgType">{{ msg }}</span>
      </div>
    </div>

    <div class="assets-block">
      <div class="ab-title">Supported collateral</div>
      <div class="assets-grid">
        <div v-for="a in assets" :key="a.asset" class="asset-card" :class="a.tier">
          <span class="ac-sym">{{ a.asset }}</span>
          <span class="ac-kind">{{ a.kind.replace('_',' ') }}</span>
          <span class="ac-ltv">{{ Math.round(a.max_ltv*100) }}% LTV</span>
          <span class="ac-tier" :class="a.tier">{{ a.tier }}</span>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref, inject, onMounted } from "vue";
import { getAssets, quote, openLoan } from "@/api/index.js";

const wallet = inject("wallet");
const assets = ref([]), asset = ref("WIF"), amount = ref("1000");
const quoting = ref(false), opening = ref(false);
const quoteResult = ref(null), msg = ref(""), msgType = ref("");

async function load() { try { assets.value = (await getAssets()).data.assets; } catch {} }
async function getQuote() {
  quoting.value = true; msg.value = "";
  try { quoteResult.value = (await quote({ wallet: wallet.value, asset: asset.value, collateral_amount: parseFloat(amount.value) })).data; }
  catch (e) { msg.value = e.response?.data?.error || e.message; msgType.value = "err"; }
  finally { quoting.value = false; }
}
async function confirm() {
  opening.value = true; msg.value = "";
  try {
    const r = await openLoan({ wallet: wallet.value, asset: asset.value, collateral_amount: parseFloat(amount.value) });
    msg.value = `Loan opened — ${r.data.principal_sol.toFixed(4)} SOL sent.`; msgType.value = "ok";
  } catch (e) { msg.value = e.response?.data?.error || e.message; msgType.value = "err"; }
  finally { opening.value = false; }
}
onMounted(load);
</script>

<style scoped>
.borrow { display: flex; flex-direction: column; gap: 20px; }
.hero { text-align: center; padding: 20px 0 4px; }
.hero h1 { font-size: 26px; color: var(--accent); margin-bottom: 6px; }
.hero p { font-size: 13px; color: var(--muted); }
.panel { background: var(--surface); border: 1px solid var(--border); border-radius: 8px; padding: 20px; display: flex; flex-direction: column; gap: 16px; }
.form-row { display: flex; gap: 8px; }
.inp { background: var(--bg); border: 1px solid var(--border); color: var(--text); font-family: var(--font); font-size: 12px; padding: 9px 12px; border-radius: 6px; }
.form-row .inp:first-child { flex: 2; }
.form-row .inp:nth-child(2) { flex: 1; }
.btn { background: var(--surface); border: 1px solid var(--border); color: var(--muted); padding: 9px 18px; border-radius: 6px; cursor: pointer; font-family: var(--font); font-size: 12px; }
.btn:hover { border-color: var(--accent); color: var(--accent); }
.btn:disabled { opacity: 0.4; cursor: not-allowed; }
.btn-accent { background: var(--accent); border-color: var(--accent); color: #000; font-weight: 700; }
.quote { background: var(--bg); border: 1px solid var(--border); border-radius: 8px; padding: 16px; display: flex; flex-direction: column; gap: 12px; }
.q-big { display: flex; align-items: baseline; gap: 10px; }
.q-out { font-size: 28px; font-weight: 700; color: var(--accent); }
.q-label { font-size: 11px; color: var(--muted); text-transform: uppercase; }
.q-rows { display: flex; gap: 24px; }
.qr { display: flex; flex-direction: column; gap: 2px; }
.ql { font-size: 10px; color: var(--muted); text-transform: uppercase; }
.qv { font-size: 13px; }
.qv.down { color: var(--down); }
.msg { font-size: 12px; }
.msg.ok { color: var(--up); } .msg.err { color: var(--down); }
.assets-block { display: flex; flex-direction: column; gap: 10px; }
.ab-title { font-size: 11px; color: var(--muted); text-transform: uppercase; letter-spacing: 0.5px; }
.assets-grid { display: grid; grid-template-columns: repeat(auto-fill, minmax(150px, 1fr)); gap: 10px; }
.asset-card { background: var(--surface); border: 1px solid var(--border); border-radius: 8px; padding: 12px; display: flex; flex-direction: column; gap: 4px; }
.asset-card.blue { border-left: 3px solid var(--accent2); }
.asset-card.stable { border-left: 3px solid var(--up); }
.asset-card.mid { border-left: 3px solid var(--warn); }
.asset-card.degen { border-left: 3px solid var(--down); }
.ac-sym { font-weight: 700; font-size: 14px; }
.ac-kind { font-size: 10px; color: var(--muted); }
.ac-ltv { font-size: 12px; color: var(--accent); }
.ac-tier { font-size: 9px; text-transform: uppercase; align-self: flex-start; padding: 1px 6px; border-radius: 3px; background: var(--border); color: var(--muted); }
</style>
