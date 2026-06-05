<template>
  <div class="score-view">
    <div class="page-header">
      <h1>Golgi Score</h1>
      <button class="btn" @click="load">Refresh</button>
    </div>
    <div v-if="p" class="score-card" :class="p.band">
      <div class="big">
        <span class="num" :class="p.band">{{ p.score }}</span>
        <span class="band" :class="p.band">{{ p.band }}</span>
      </div>
      <div class="gauge"><div class="gauge-fill" :class="p.band" :style="{ width: ((p.score-300)/600*100)+'%' }"></div></div>
      <div class="factors">
        <div class="f"><span class="fl">Repaid</span><span class="fv">{{ p.loans_repaid }}/{{ p.loans_taken }}</span></div>
        <div class="f"><span class="fl">Streak</span><span class="fv">{{ p.streak }}</span></div>
        <div class="f"><span class="fl">Liquidations</span><span class="fv" :class="p.liquidations ? 'down' : ''">{{ p.liquidations }}</span></div>
        <div class="f"><span class="fl">Volume repaid</span><span class="fv">◎{{ p.volume_repaid_sol.toFixed(2) }}</span></div>
      </div>
      <div class="terms">
        <span class="tl">Your terms:</span>
        <span class="tv">LTV {{ p.terms.ltv_bonus >= 0 ? '+' : '' }}{{ Math.round(p.terms.ltv_bonus*100) }}%</span>
        <span class="tv">rate {{ p.terms.rate_adjustment >= 0 ? '+' : '' }}{{ Math.round(p.terms.rate_adjustment*100) }}%</span>
      </div>
    </div>
    <p class="note">Every clean repayment raises your score and improves your terms. A liquidation knocks it down and resets your streak.</p>
  </div>
</template>

<script setup>
import { ref, inject, onMounted } from "vue";
import { getScore } from "@/api/index.js";

const wallet = inject("wallet");
const p = ref(null);
async function load() { try { p.value = (await getScore(wallet.value)).data; } catch {} }
onMounted(load);
</script>

<style scoped>
.score-view { display: flex; flex-direction: column; gap: 16px; }
.page-header { display: flex; justify-content: space-between; align-items: center; }
.page-header h1 { font-size: 18px; color: var(--accent); }
.btn { background: var(--surface); border: 1px solid var(--border); color: var(--muted); padding: 6px 14px; border-radius: 6px; cursor: pointer; font-family: var(--font); font-size: 12px; }
.score-card { background: var(--surface); border: 1px solid var(--border); border-radius: 8px; padding: 24px; display: flex; flex-direction: column; gap: 16px; }
.big { display: flex; align-items: baseline; gap: 12px; }
.num { font-size: 48px; font-weight: 700; }
.num.prime, .num.strong { color: var(--up); } .num.fair { color: var(--accent); } .num.building { color: var(--warn); } .num.subprime { color: var(--down); }
.band { font-size: 14px; text-transform: uppercase; }
.gauge { height: 8px; background: var(--border); border-radius: 4px; overflow: hidden; }
.gauge-fill { height: 100%; }
.gauge-fill.prime, .gauge-fill.strong { background: var(--up); } .gauge-fill.fair { background: var(--accent); } .gauge-fill.building { background: var(--warn); } .gauge-fill.subprime { background: var(--down); }
.factors { display: flex; gap: 28px; flex-wrap: wrap; }
.f { display: flex; flex-direction: column; gap: 2px; }
.fl { font-size: 10px; color: var(--muted); text-transform: uppercase; }
.fv { font-size: 15px; }
.fv.down { color: var(--down); }
.terms { display: flex; gap: 12px; align-items: center; border-top: 1px solid var(--border); padding-top: 12px; }
.tl { font-size: 11px; color: var(--muted); }
.tv { font-size: 12px; background: var(--bg); padding: 3px 10px; border-radius: 5px; color: var(--accent); }
.note { font-size: 11px; color: var(--muted); }
</style>
