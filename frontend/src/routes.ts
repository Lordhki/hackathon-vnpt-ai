export function noticeUrl(code: string, version: string) {
  return '/co-hoi/' + [code, version].map(encodeURIComponent).join('/')
}

export function caseUrl(code: string, version: string) {
  return '/du-thau/' + [code, version].map(encodeURIComponent).join('~')
}

export function replaceLegacyRoute() {
  if (location.pathname !== '/') return
  const params = new URLSearchParams(location.search)
  const work = params.get('tab') === 'du-thau'
  const code = params.get('tbmt')
  const version = params.get('phien-ban')
  if (!work && !code && (!params.size || params.has('days') || params.has('view'))) return
  const target = code && version
    ? (work ? caseUrl : noticeUrl)(code, version)
    : work ? '/du-thau' : '/co-hoi'
  for (const name of ['tab', 'tbmt', 'phien-ban']) params.delete(name)
  history.replaceState(history.state, '', target + (params.size ? '?' + params : '') + location.hash)
}

export function routeParts() {
  return location.pathname.split('/').filter(Boolean).map(part => {
    try { return decodeURIComponent(part) }
    catch { return '' }
  })
}
