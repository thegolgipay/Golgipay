<template>
  <div id="golgipay">
    <nav class="navbar">
      <div class="brand">
        <span class="logo">🧬</span>
        <span class="brand-name">Golgipay</span>
        <span class="brand-sub">Lend on Solana · Telegram-first</span>
      </div>
      <div class="nav-links">
        <router-link to="/">Borrow</router-link>
        <router-link to="/loans">Loans</router-link>
        <router-link to="/score">Score</router-link>
      </div>
      <div class="status">
        <input v-model="wallet" class="wallet-input" placeholder="wallet address" />
        <span class="dot" :class="online ? 'ok' : 'err'"></span>
      </div>
    </nav>
    <main class="main"><router-view :wallet="wallet" /></main>
  </div>
</template>

<script setup>
import { ref, onMounted, provide } from "vue";
import axios from "axios";
const online = ref(false);
const wallet = ref("DemoWa11et1111111111111111111111111111111111");
provide("wallet", wallet);
onMounted(async () => {
  try { await axios.get("/health"); online.value = true; } catch { online.value = false; }
});
</script>

<style>
:root {
  --bg: #0a0c08;
  --surface: #12150d;
  --border: #20251a;
  --accent: #b8e62e;
  --accent2: #6ee7b7;
  --up: #4ade80;
  --down: #f87171;
  --warn: #fbbf24;
  --text: #eef0e6;
  --muted: #5c6450;
  --font: "JetBrains Mono", "Cascadia Code", monospace;
}
* { box-sizing: border-box; margin: 0; padding: 0; }
body { background: var(--bg); color: var(--text); font-family: var(--font); font-size: 13px; line-height: 1.6; }
#golgipay { min-height: 100vh; display: flex; flex-direction: column; }
.navbar { display: flex; align-items: center; gap: 24px; padding: 12px 24px; background: var(--surface); border-bottom: 1px solid var(--border); position: sticky; top: 0; z-index: 100; }
.brand { display: flex; align-items: center; gap: 8px; }
.logo { font-size: 16px; }
.brand-name { font-size: 16px; font-weight: 700; color: var(--accent); }
.brand-sub { font-size: 11px; color: var(--muted); border-left: 1px solid var(--border); padding-left: 10px; }
.nav-links { display: flex; gap: 16px; margin-left: auto; }
.nav-links a { color: var(--muted); text-decoration: none; font-size: 12px; transition: color 0.2s; }
.nav-links a:hover, .nav-links a.router-link-active { color: var(--accent); }
.status { display: flex; align-items: center; gap: 8px; }
.wallet-input { background: var(--bg); border: 1px solid var(--border); color: var(--text); font-family: var(--font); font-size: 11px; padding: 5px 10px; border-radius: 6px; width: 160px; }
.dot { width: 7px; height: 7px; border-radius: 50%; }
.dot.ok { background: var(--up); }
.dot.err { background: var(--down); }
.main { flex: 1; padding: 24px; max-width: 1100px; width: 100%; margin: 0 auto; }
</style>
