import { useMemo, useState } from "react";
import { ArchitecturePage } from "./pages/ArchitecturePage.jsx";
import { BugFinderPage } from "./pages/BugFinderPage.jsx";
import { ChatPage } from "./pages/ChatPage.jsx";
import { CitationsPage } from "./pages/CitationsPage.jsx";
import { FileBrowserPage } from "./pages/FileBrowserPage.jsx";
import { HomePage } from "./pages/HomePage.jsx";
import { ReadmePage } from "./pages/ReadmePage.jsx";
import { RepositoriesPage } from "./pages/RepositoriesPage.jsx";
import { SearchPage } from "./pages/SearchPage.jsx";
import { SecurityPage } from "./pages/SecurityPage.jsx";
import { SetupGuidePage } from "./pages/SetupGuidePage.jsx";
import { Sidebar } from "./components/Sidebar.jsx";

const pages = {
  home: HomePage,
  repositories: RepositoriesPage,
  files: FileBrowserPage,
  chat: ChatPage,
  search: SearchPage,
  citations: CitationsPage,
  architecture: ArchitecturePage,
  readme: ReadmePage,
  bugs: BugFinderPage,
  security: SecurityPage,
  setup: SetupGuidePage,
};

export default function App() {
  const [activePage, setActivePage] = useState("home");
  const [backendOnline] = useState(true);
  const ActivePage = useMemo(() => pages[activePage] || HomePage, [activePage]);

  return (
    <div className="flex h-screen overflow-hidden bg-app-bg text-app-text">
      <Sidebar activePage={activePage} backendOnline={backendOnline} onNavigate={setActivePage} />
      <main className="flex-1 overflow-y-auto bg-app-bg">
        <div className="mx-auto min-h-full max-w-[1200px] px-6 py-6">
          <ActivePage />
        </div>
      </main>
    </div>
  );
}
