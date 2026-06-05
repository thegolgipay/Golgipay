<template>
  <div class="loans-view">
    <div class="page-header">
      <h1>Your Loans</h1>
      <button class="btn" @click="load">Refresh</button>
    </div>
    <div v-if="loans.length === 0" class="empty">No loans for this wallet.</div>
    <div class="loans-list">
      <div v-for="l in loans" :key="l.id" class="loan-card" :class="l.status">
        <div class="lc-head">
          <span class="lc-id">{{ l.id.slice(0,8) }}</span>
          <span class="lc-asset">{{ l.collateral_amount }} {{ l.asset }}</span>
          <span class="lc-status" :class="l.status">{{ l.status }}</span>
        </div>
        <div class="lc-stats">
          <div class="ls"><span class="ll">Borrowed</span><span class="lv">◎{{ l.principal_sol.toFixed(4) }}</span></div>
          <div class="ls"><span class="ll">Debt now</span><span class="lv accent">◎{{ l.debt_sol.toFixed(4) }}</span></div>
          <div class="ls"><span class="ll">APR</span><span class="lv">{{ (l.apr*100).toFixed(1) }}%</span></div>
          <div class="ls" v-if="l.health !== undefined"><span class="ll">Health</span><span class="lv" :class="healthClass(l)">{{ l.health.toFixed(2) }}</span></div>
        </div>
        <button v-if="l.status === 'open'" class="btn-repay" @click="doRepay(l.id)">Repay ◎{{ l.debt_sol.toFixed(4) }}</button>
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref, inject, onMounted } from "vue";
import { getLoans, repay } from "@/api/index.js";

const wallet = inject("wallet");
const loans = ref([]);
const healthClass = (l) => l.health >= l.liquidation_threshold * 0.9 ? "down" : l.health >= l.liquidation_threshold * 0.7 ? "warn" : "up";

async function load() { try { loans.value = (await getLoans(wallet.value)).data.loans; } catch {} }
async function doRepay(id) { try { await repay(id); await load(); } catch {} }
onMounted(load);
</script>

<style scoped>
.loans-view { display: flex; flex-direction: column; gap: 16px; }
.page-header { display: flex; justify-content: space-between; align-items: center; }
.page-header h1 { font-size: 18px; color: var(--accent); }
.btn { background: var(--surface); border: 1px solid var(--border); color: var(--muted); padding: 6px 14px; border-radius: 6px; cursor: pointer; font-family: var(--font); font-size: 12px; }
.empty { color: var(--muted); text-align: center; padding: 60px 0; }
.loans-list { display: flex; flex-direction: column; gap: 10px; }
.loan-card { background: var(--surface); border: 1px solid var(--border); border-radius: 8px; padding: 14px; display: flex; flex-direction: column; gap: 10px; }
.loan-card.open { border-left: 3px solid var(--accent); }
.loan-card.repaid { border-left: 3px solid var(--up); opacity: 0.7; }
.loan-card.liquidated { border-left: 3px solid var(--down); opacity: 0.7; }
.lc-head { display: flex; align-items: center; gap: 10px; }
.lc-id { font-size: 11px; color: var(--muted); }
.lc-asset { font-weight: 700; }
.lc-status { margin-left: auto; font-size: 10px; padding: 1px 6px; border-radius: 3px; text-transform: uppercase; }
.lc-status.open { background: rgba(184,230,46,0.1); color: var(--accent); }
.lc-status.repaid { background: rgba(74,222,128,0.1); color: var(--up); }
.lc-status.liquidated { background: rgba(248,113,113,0.1); color: var(--down); }
.lc-stats { display: flex; gap: 22px; }
.ls { display: flex; flex-direction: column; gap: 2px; }
.ll { font-size: 10px; color: var(--muted); text-transform: uppercase; }
.lv { font-size: 13px; }
.accent { color: var(--accent); }
.up { color: var(--up); } .warn { color: var(--warn); } .down { color: var(--down); }
.btn-repay { align-self: flex-start; background: var(--accent); border: none; color: #000; font-weight: 700; padding: 7px 14px; border-radius: 6px; cursor: pointer; font-family: var(--font); font-size: 12px; }
</style>
