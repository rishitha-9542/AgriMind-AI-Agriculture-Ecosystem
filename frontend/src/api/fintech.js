import apiClient from './client';

export const fintechApi = {
  listEnwrs: () => apiClient.get('/fintech/enwrs'),
  issueEnwr: (payload) => apiClient.post('/fintech/enwrs', payload),
  listLoans: () => apiClient.get('/fintech/pledge-loans'),
  pledgeLoan: (enwrId, payload) => apiClient.post(`/fintech/enwrs/${enwrId}/pledge`, payload),
  markToMarket: (loanId, price) => apiClient.post(`/fintech/pledge-loans/${loanId}/mark-to-market`, { benchmark_price_inr_qtl: price }),
  repayLoan: (loanId, amount) => apiClient.post(`/fintech/pledge-loans/${loanId}/repay`, { amount_inr: amount }),
  listCreditLines: () => apiClient.get('/fintech/credit-lines'),
  createCreditLine: (payload) => apiClient.post('/fintech/credit-lines', payload),
};
