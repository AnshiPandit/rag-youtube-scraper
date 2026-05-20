import { BrowserRouter, Routes, Route, Link, useLocation } from "react-router-dom"
import Home from "./pages/Home"
import History from "./pages/History"

function Nav() {
  const { pathname } = useLocation()
  const link = "px-4 py-2 text-sm rounded-lg font-medium"
  const active = "bg-blue-50 text-blue-600"
  const inactive = "text-gray-500 hover:text-gray-800"

  return (
    <nav className="border-b border-gray-200 px-4 py-3 flex gap-2">
      <Link to="/" className={`${link} ${pathname === "/" ? active : inactive}`}>
        Summarize
      </Link>
      <Link to="/history" className={`${link} ${pathname === "/history" ? active : inactive}`}>
        History
      </Link>
    </nav>
  )
}

export default function App() {
  return (
    <BrowserRouter>
      <div className="min-h-screen bg-white">
        <Nav />
        <Routes>
          <Route path="/" element={<Home />} />
          <Route path="/history" element={<History />} />
        </Routes>
      </div>
    </BrowserRouter>
  )
}