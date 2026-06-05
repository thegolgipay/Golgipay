import axios from "axios";
const api = axios.create({ baseURL: "/api", timeout: 60000, headers: { "Content-Type": "application/json" } });
export default api;

export const quote = (data) => api.post("/loan/quote", data);
export const openLoan = (data) => api.post("/loan/open", data);
export const repay = (id, amount = null) => api.post(`/loan/${id}/repay`, amount ? { amount } : {});
export const getLoans = (wallet) => api.get("/loans", { params: { wallet } });
export const getScore = (wallet) => api.get(`/score/${wallet}`);
export const getAssets = () => api.get("/assets/");
export const assessAsset = (asset) => api.post("/assets/assess", { asset });
