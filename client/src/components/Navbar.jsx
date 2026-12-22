import { Link, NavLink, useNavigate } from 'react-router-dom'
import { useAuth } from '../auth'
import { useRealtime } from '../realtime'

export default function Navbar() {
  const { user, logout } = useAuth()
  const { connected, totalUnread } = useRealtime()
  const navigate = useNavigate()

  return (
    <header className="navbar">
      <div className="container navbar-inner">
        <Link to="/" className="brand">Thrift Market</Link>
        <nav>
          <NavLink to="/" end>Browse</NavLink>
          {user && (
            <>
              <NavLink to="/sell">Sell an item</NavLink>
              <NavLink to="/my-listings">My listings</NavLink>
              <NavLink to="/orders">Orders</NavLink>
              <NavLink to="/messages">
                Inbox {totalUnread > 0 && <span className="badge">{totalUnread}</span>}
              </NavLink>
            </>
          )}
        </nav>
        <div className="navbar-user">
          {user ? (
            <>
              <span className={`dot ${connected ? 'online' : 'offline'}`} title={connected ? 'Live connection open' : 'Connecting…'} />
              <span className="muted">{user.username}</span>
              <button className="btn btn-ghost" onClick={() => { logout(); navigate('/') }}>Log out</button>
            </>
          ) : (
            <Link className="btn" to="/login">Log in</Link>
          )}
        </div>
      </div>
    </header>
  )
}
