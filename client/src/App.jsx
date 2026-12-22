import { Route, Routes } from 'react-router-dom'
import { RequireAuth } from './auth'
import Navbar from './components/Navbar'
import Browse from './pages/Browse'
import ListingDetail from './pages/ListingDetail'
import Login from './pages/Login'
import Messages from './pages/Messages'
import MyListings from './pages/MyListings'
import Orders from './pages/Orders'
import Sell from './pages/Sell'

const protect = (page) => <RequireAuth>{page}</RequireAuth>

export default function App() {
  return (
    <>
      <Navbar />
      <main className="container">
        <Routes>
          <Route path="/" element={<Browse />} />
          <Route path="/login" element={<Login />} />
          <Route path="/listings/:id" element={<ListingDetail />} />
          <Route path="/sell" element={protect(<Sell />)} />
          <Route path="/listings/:id/edit" element={protect(<Sell />)} />
          <Route path="/my-listings" element={protect(<MyListings />)} />
          <Route path="/orders" element={protect(<Orders />)} />
          <Route path="/messages" element={protect(<Messages />)} />
          <Route path="/messages/:partnerId" element={protect(<Messages />)} />
          <Route path="*" element={<p className="empty">Page not found.</p>} />
        </Routes>
      </main>
    </>
  )
}
