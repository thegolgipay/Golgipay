import { createRouter, createWebHistory } from "vue-router";
import Borrow from "@/views/Borrow.vue";
import Loans from "@/views/Loans.vue";
import Score from "@/views/Score.vue";

export default createRouter({
  history: createWebHistory(),
  routes: [
    { path: "/", name: "Borrow", component: Borrow },
    { path: "/loans", name: "Loans", component: Loans },
    { path: "/score", name: "Score", component: Score },
  ],
});
