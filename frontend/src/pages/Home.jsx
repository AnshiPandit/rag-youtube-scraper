import { useState } from "react"
import { api } from "../api"

export default function Home() {
  const [url, setUrl] = useState("")
  const [loading, setLoading] = useState(false)
  const [result, setResult] = useState(null)
  const [error, setError] = useState(null)

  async function handleSummarize() {
    if (!url.trim()) return
    setLoading(true)
    setError(null)
    setResult(null)

    try {
      const res = await api.post("/summarize", { url })
      setResult(res.data)
    } catch (err) {
      setError(err.response?.data?.detail || "Something went wrong")
    } finally {
      setLoading(false)
    }
  }

  return (
    <div className="max-w-2xl mx-auto py-12 px-4">
      <h1 className="text-3xl font-bold text-gray-900 mb-2">YouTube Summarizer</h1>
      <p className="text-gray-500 mb-8">Paste a YouTube URL to get an AI summary + key timestamps</p>

      {/* Input */}
      <div className="flex gap-2 mb-8">
        <input
          type="text"
          value={url}
          onChange={e => setUrl(e.target.value)}
          onKeyDown={e => e.key === "Enter" && handleSummarize()}
          placeholder="https://youtube.com/watch?v=..."
          className="flex-1 border border-gray-300 rounded-lg px-4 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-blue-500"
        />
        <button
          onClick={handleSummarize}
          disabled={loading}
          className="bg-blue-600 text-white px-5 py-2 rounded-lg text-sm font-medium hover:bg-blue-700 disabled:opacity-50"
        >
          {loading ? "Summarizing..." : "Summarize"}
        </button>
      </div>

      {/* Error */}
      {error && (
        <div className="bg-red-50 text-red-700 border border-red-200 rounded-lg px-4 py-3 text-sm mb-6">
          {error}
        </div>
      )}

      {/* Result */}
      {result && (
        <div className="space-y-6">
          {result.title && (
            <div>
              <h2 className="text-xl font-semibold text-gray-900">{result.title}</h2>
              {result.channel && <p className="text-sm text-gray-500">{result.channel}</p>}
              <a
                href={result.url}
                target="_blank"
                rel="noreferrer"
                className="text-blue-600 text-sm hover:underline break-all"
              >
                {result.url}
              </a>
            </div>
          )}

          <div>
            <h2 className="text-lg font-semibold text-gray-800 mb-2">Summary</h2>
            <p className="text-gray-600 text-sm leading-relaxed">{result.summary}</p>
          </div>

          <div>
            <h2 className="text-lg font-semibold text-gray-800 mb-3">Key Moments</h2>
            <ul className="space-y-2">
              {result.key_moments.map((moment, i) => (
                <li key={i} className="flex gap-3 text-sm">
                  <span className="text-blue-600 font-mono font-medium shrink-0">
                    [{moment.timestamp}]
                  </span>
                  <span className="text-gray-600">{moment.description}</span>
                </li>
              ))}
            </ul>
          </div>
        </div>
      )}
    </div>
  )
}