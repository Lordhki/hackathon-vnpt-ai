export type Status = 'verified' | 'pending' | 'rejected'
export type Tender = { id: string; name: string; sector: string; deadline: string; status: Status; evidence: string; value: number; capital: number; hours: number }
export type Evidence = { id: string; name: string; status: Status; tenders: string[] }
export type Workspace = { tenders: Tender[]; evidence: Evidence[] }
export type Budget = { hours: number; capital: number }
type Choice = Budget & { ids: string[]; value: number }
export type Portfolio = { optimal: Choice; baseline: Choice; reasons: Record<string, string> }
export type Field = { key: string; label: string; value: number; unit: string; page: number; text: string; method: string }
export type Reading = { source: { name: string; url: string; evidencePage: number }; fields: Field[] }
export type Benchmark = {
  publicReading: { id: string; source: string; edition: string; expected: number; correct: number; wrong: number; missed: number; pageCorrect: number; blankExpected: number; blankCorrect: number }[]
  reading: { source: string; url: string; page: number; split: string; expected: number; correct: number; wrong: number; missed: number; pageCorrect: number }[]
  portfolio: { id: string; excluded: string; violations: number; hours: number; capital: number; optimal: Choice; baseline: Choice; passed: boolean }[]
}
export const post = (body: object, method = 'POST'): RequestInit => ({
  method, headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(body),
})
export async function api<T>(path: string, init?: RequestInit): Promise<T> {
  const response = await fetch('/api/' + path, init)
  if (!response.ok) {
    const payload = await response.json().catch(() => null)
    throw new Error(typeof payload?.detail === 'string' ? payload.detail : 'Yêu cầu chưa hoàn tất. Vui lòng thử lại.')
  }
  return response.json()
}

export type PublicTender = {
  id: string; name: string; sector: string; edition: string; notice: string | null
  pages: number; page: number; overviewPage: number; url: string; publisher: string; warning: string | null
}
export type PublicReading = { source: PublicTender; fields: Field[] }
