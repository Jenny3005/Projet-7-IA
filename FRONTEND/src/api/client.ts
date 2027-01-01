import { useReglages } from '@/stores/reglages'

export class ApiError extends Error {
  constructor(
    public status: number,
    message: string
  ) {
    super(message)
  }
}

/** Appel au BACKEND. Avec un `formulaire`, la requête est un POST. */
export async function api<T>(
  chemin: string,
  options: { methode?: string; entetes?: Record<string, string>; formulaire?: FormData; signal?: AbortSignal } = {}
): Promise<T> {
  const { apiUrl } = useReglages.getState()
  let reponse: Response
  try {
    reponse = await fetch(`${apiUrl.replace(/\/$/, '')}${chemin}`, {
      method: options.methode ?? (options.formulaire ? 'POST' : 'GET'),
      headers: options.entetes,
      body: options.formulaire,
      signal: options.signal,
    })
  } catch (e) {
    if (options.signal?.aborted) throw e
    throw new ApiError(0, `BACKEND injoignable (${apiUrl})`)
  }
  if (!reponse.ok) {
    let message = `Erreur ${reponse.status}`
    try {
      const j = await reponse.json()
      if (typeof j.detail === 'string') message = j.detail
    } catch {
      /* corps non JSON */
    }
    throw new ApiError(reponse.status, message)
  }
  if (reponse.status === 204) return undefined as T
  return reponse.json() as Promise<T>
}
