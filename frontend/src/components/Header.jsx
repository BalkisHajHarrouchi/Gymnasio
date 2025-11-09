// frontend/src/components/Header.jsx
import React from "react";
import { Link } from "react-router-dom";

export default function Header() {
  return (
    <div className="container">
      <div className="page-head">
        <h1>Fitness Planner</h1>
        <div className="top-actions">
          <Link className="btn ghost" to="/">Edit profile</Link>
          <Link className="btn primary" to="/dashboard">Dashboard</Link>
          <Link className="btn" to="/showcase">Live Showcase</Link>
        </div>
      </div>
    </div>
  );
}
