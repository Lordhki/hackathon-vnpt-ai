import { useEffect, useState } from 'react'
import { api } from './api'

export const savedQuery = '?saved_only=true'
export const jsonRequest = (method: string, body: object): RequestInit => ({
  method, headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(body),
})

export function useBidData<T>(path: string | null) {
  const [state, setState] = useState<{ path: string; data?: T; error?: string }>()
  const [attempt, setAttempt] = useState(0)
  useEffect(() => {
    if (path === null) return
    const controller = new AbortController()
    api<T>(path, { signal: controller.signal }).then(
      data => { if (!controller.signal.aborted) setState({ path, data }) },
      error => { if (!controller.signal.aborted) setState({ path, error: error.message }) },
    )
    return () => controller.abort()
  }, [path, attempt])
  return {
    ...((state?.path === path && state) || {}),
    refresh: () => setAttempt(value => value + 1),
    retry: () => { setState(undefined); setAttempt(value => value + 1) },
  }
}
