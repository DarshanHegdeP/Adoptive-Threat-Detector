import axios from 'axios'

const api = axios.create({
  baseURL: 'http://localhost:8000',
  timeout: 60000,
})

export const runPipeline = (params = {}) =>
  api.get('/api/pipeline/run', { params }).then(r => r.data)

export const getUsers = () =>
  api.get('/api/users').then(r => r.data)

export const getUserSessions = (userId, limit = 50) =>
  api.get(`/api/user/${userId}/sessions`, { params: { limit } }).then(r => r.data)

export const getUserAnomaly = (userId) =>
  api.get(`/api/user/${userId}/anomaly`).then(r => r.data)

export const getUserRisk = (userId) =>
  api.get(`/api/user/${userId}/risk`).then(r => r.data)

export const getUserTrust = (userId) =>
  api.get(`/api/user/${userId}/trust`).then(r => r.data)

export const getUserPeer = (userId) =>
  api.get(`/api/user/${userId}/peer`).then(r => r.data)

export const getAnomalyDistribution = () =>
  api.get('/api/anomaly/distribution').then(r => r.data)

export const getAlerts = (limit = 50) =>
  api.get('/api/alerts', { params: { limit } }).then(r => r.data)

export const getEvaluation = () =>
  api.get('/api/evaluation').then(r => r.data)

export const getEvaluationCurves = () =>
  api.get('/api/evaluation/curves').then(r => r.data)

export const getDriftSummary = () =>
  api.get('/api/drift').then(r => r.data)

export const submitFeedback = (payload) =>
  api.post('/api/feedback', payload).then(r => r.data)

export const getFeedback = () =>
  api.get('/api/feedback').then(r => r.data)

export default api
