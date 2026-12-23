import { useState } from "react";
import Navbar from "./components/Navbar";
import AppRoutes from "./routes/AppRoutes";

function App() {
  const [user, setUser] = useState(null);
  function handleLogut() {
    setUser(null);
  }
  return (
    <>
      <Navbar user={user} onLogout={handleLogut} />

      <main>
        <AppRoutes setUser={setUser} />
      </main>
    </>
  );
}

export default App;
