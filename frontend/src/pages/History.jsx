import { useEffect, useState } from "react"
import { api } from "../api"

export default function History() {
  const [summaries, setSummaries] = useState([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState(null)

  useEffect(() => {
    // useEffect runs when the component first loads
    // We fetch all summaries from the backend immediately
    api.get("/summaries")
      .then(res => setSummaries(res.data.summaries))
      .catch(err => setError(err.response?.data?.detail || "Could not load history. Is the backend running?"))
      .finally(() => setLoading(false))
  }, []) // empty [] means "run once on mount"

  if (loading) return (
    <div className="max-w-2xl mx-auto py-12 px-4 text-gray-500 text-sm">
      Loading history...
    </div>
  )

  if (error) return (
    <div className="max-w-2xl mx-auto py-12 px-4">
      <div className="bg-red-50 text-red-700 border border-red-200 rounded-lg px-4 py-3 text-sm">
        {error}
      </div>
    </div>
  )

  return (
    <div className="max-w-2xl mx-auto py-12 px-4">
      <h1 className="text-3xl font-bold text-gray-900 mb-2">History</h1>
      <p className="text-gray-500 mb-8">{summaries.length} videos summarized</p>

      {summaries.length === 0 ? (
        <p className="text-gray-400 text-sm">No summaries yet. Go summarize something!</p>
      ) : (
        <div className="space-y-8">
          {summaries.map(s => (
            <div key={s.id} className="border border-gray-200 rounded-xl p-5">
              {s.title && (
                <h2 className="text-base font-semibold text-gray-900">{s.title}</h2>
              )}
              {s.channel && <p className="text-xs text-gray-500 mb-1">{s.channel}</p>}
              <a
                href={s.url}
                target="_blank"
                rel="noreferrer"
                className="text-blue-600 text-sm hover:underline break-all"
              >
                {s.url}
              </a>
              <p className="text-xs text-gray-400 mt-1 mb-3">
                {new Date(s.created_at).toLocaleDateString()}
              </p>
              <p className="text-gray-600 text-sm leading-relaxed mb-4">{s.summary}</p>
              <ul className="space-y-1">
                {s.key_moments.map((m, i) => (
                  <li key={i} className="flex gap-3 text-sm">
                    <span className="text-blue-600 font-mono font-medium shrink-0">[{m.timestamp}]</span>
                    <span className="text-gray-500">{m.description}</span>
                  </li>
                ))}
              </ul>
            </div>
          ))}
        </div>
      )}
    </div>
  )
}