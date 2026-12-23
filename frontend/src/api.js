const KEY = 'token'
export const getToken = () => sessionStorage.getItem(KEY)
export const setToken = (token) =>
  token ? sessionStorage.setItem(KEY, token) : sessionStorage.removeItem(KEY)

export async function api(path, options = {}) {
  const headers = { ...options.headers }
  if (getToken()) headers.Authorization = `Bearer ${getToken()}`
  let response
  try {
    response = await fetch(`/api${path}`, { ...options, headers })
  } catch {
    throw new Error('Could not reach the server. Check your connection and try again.')
  }
  if (response.status === 204) return null
  const body = await response.json().catch(() => ({}))
  if (!response.ok) {
    const { detail } = body
    const message = Array.isArray(detail)
      ? detail.map((d) => `${d.loc.at(-1)}: ${d.msg}`).join('. ')
      : detail
    throw Object.assign(new Error(message || 'Something went wrong. Try again.'), {
      status: response.status,
    })
  }
  return body
}
