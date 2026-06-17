import request from './request.js'

export function listCleaningTasks(params) {
  return request.get('/cleaning', { params })
}

export function listCleaners() {
  return request.get('/cleaning/cleaners')
}

export function createCleaningTask(data) {
  return request.post('/cleaning', data)
}

export function assignCleaner(id, cleanerId) {
  return request.post(`/cleaning/${id}/assign`, { cleaner_id: cleanerId })
}

export function startCleaning(id) {
  return request.post(`/cleaning/${id}/start`)
}

export function completeCleaning(id) {
  return request.post(`/cleaning/${id}/complete`)
}

export function passInspection(id) {
  return request.post(`/cleaning/${id}/pass`)
}

export function failInspection(id, remark) {
  return request.post(`/cleaning/${id}/fail`, { remark })
}

export function updateCleaningTask(id, data) {
  return request.put(`/cleaning/${id}`, data)
}

export function deleteCleaningTask(id) {
  return request.delete(`/cleaning/${id}`)
}
