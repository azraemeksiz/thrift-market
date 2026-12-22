// fetch wrapper for /api calls, adds the token

export class ApiError extends Error {
  constructor(status, message) {
    super(message)
    this.status = status
  }
}

export function getToken() {
  return localStorage.getItem('token')
}

export async function api(path, { method = 'GET', body } = {}) {
  const token = getToken()
  const headers = {}
  if (token) headers.Authorization = `Bearer ${token}`
  if (body !== undefined) headers['Content-Type'] = 'application/json'

  let res
  try {
    res = await fetch(`/api${path}`, {
      method,
      headers,
      body: body !== undefined ? JSON.stringify(body) : undefined,
    })
  } catch {
    throw new ApiError(0, 'Cannot reach the server')
  }

  if (res.status === 204) return null
  const data = await res.json().catch(() => null)

  if (!res.ok) {
    // token expired -> logout
    if (res.status === 401 && token) window.dispatchEvent(new Event('auth:expired'))
    let detail = data?.detail
    // fastapi validation errors come as a list
    if (Array.isArray(detail)) detail = detail.map((d) => `${d.loc?.at(-1)}: ${d.msg}`).join(', ')
    throw new ApiError(res.status, detail || `Request failed (${res.status})`)
  }
  return data
}
