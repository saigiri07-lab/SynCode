
import { useEffect, useState } from "react";
import {
  BookOpen,
  Boxes,
  FileText,
  GitBranch,
  ChartNoAxesCombined,
  Search,
  ChevronDown,
  CircleHelp,
  Sparkles,
  Upload,
  FolderGit2,
  ClipboardCheck,
  Network,
  History,
} from "lucide-react";

const helpSections = [
  {
    title: "Project Analysis Using a ZIP File",
    icon: Upload,
    description: "Complete workflow for analysing a project uploaded as a ZIP archive.",
    topics: [
      {
        question: "Step 1 — Create a new project",
        answer:
          "Open Projects from the sidebar. Select the option to create a project and enter the required project details. Choose the ZIP or uploaded-source workflow as the project source type, according to the options displayed in your workspace.",
      },
      {
        question: "Step 2 — Prepare your ZIP file",
        answer:
          "Prepare a ZIP archive containing your project's source code. Make sure it contains the relevant source files and folder structure. Avoid uploading unrelated files or unnecessary generated folders.",
      },
      {
        question: "Step 3 — Upload the ZIP file",
        answer:
          "Open your newly created project and use its upload option. Select your ZIP archive and wait for the upload and processing operation to finish. Check the displayed result before proceeding.",
      },
      {
        question: "Step 4 — Create and select project versions",
        answer:
          "Upload the initial ZIP as Version 1 and analyze it first. This establishes the baseline for the project; zero changed components and zero documentation suggestions are expected at this stage because there is no earlier version to compare. After making code changes, upload the updated ZIP as Version 2 and analyze it. SynCode compares Version 2 with the Version 1 baseline and generates documentation suggestions where relevant changes are detected.",
      },
      {
        question: "Step 5 — Run Documentation Intelligence",
        answer:
          "Open Documentation from the sidebar, select your project and version, and run the analysis. Analyze Version 1 first to establish the baseline. Then analyze Version 2 after uploading the changed ZIP. Suggestions are generated from the differences detected against the baseline; the first baseline analysis may correctly return zero suggestions.",
      },
      {
        question: "Step 6 — Examine the analysis results",
        answer:
          "Review the changed components, documentation impact information, and impact graph. Explore the graph to understand relationships between components and documentation. Read the available evidence before making review decisions.",
      },
      {
        question: "Step 7 — Review documentation suggestions",
        answer:
          "Inspect the proposed documentation changes and their supporting information. Review the content carefully before accepting or rejecting a suggestion. Refer to review history to examine recorded review activity when available.",
      },
      {
        question: "What should a successful ZIP analysis give me?",
        answer:
          "The first ZIP analysis (Version 1) establishes the baseline and may show zero suggestions. The second analysis (Version 2) compares the updated project with Version 1 and can generate suggestions for relevant code and documentation changes. SynCode also maintains an inventory of individual program files: every analyzed file should remain listed even when it has zero suggestions or a limitation, such as an intentionally empty file.",
      },
    ],
  },
  {
    title: "Project Analysis Using GitHub",
    icon: FolderGit2,
    description: "Complete workflow for importing and analysing a GitHub repository.",
    topics: [
      {
        question: "Step 1 — Connect your GitHub account",
        answer:
          "Open GitHub from the SynCode sidebar. Select the GitHub connection option and follow the GitHub App installation and authorization process. Grant the app access to the repository you want to import.",
      },
      {
        question: "Step 2 — Create a GitHub-backed project",
        answer:
          "Open Projects and create a project. Enter the required project details and select GitHub as the source type. Provide the repository URL where requested.",
      },
      {
        question: "Step 3 — Import the repository",
        answer:
          "Open GitHub Integration. Select the relevant GitHub-backed project and enter the repository URL in the import area. Use Import and wait for the operation to complete. SynCode should report the result and create a project version when the import succeeds.",
      },
      {
        question: "Step 4 — Select the imported project",
        answer:
          "After a successful import, select the corresponding project in the SynCode workspace. Confirm that the imported version is available before starting the documentation analysis.",
      },
      {
        question: "Step 5 — Run Documentation Intelligence",
        answer:
          "Open Documentation, select the GitHub-backed project, and run the first analysis to establish the repository baseline. After changes are made to the GitHub repository, run the analysis again. The subsequent analysis compares the current repository state with the baseline and can generate documentation suggestions for relevant changes.",
      },
      {
        question: "Why can the first GitHub analysis show zero suggestions?",
        answer:
          "The first analysis establishes the repository baseline. Since there is no earlier analyzed state to compare, zero changed components and zero suggestions can be expected. After the repository changes, run the analysis again. SynCode compares the newer state with the baseline and generates suggestions where relevant changes are detected.",
      },
      {
        question: "Step 6 — Examine the impact graph",
        answer:
          "Inspect the changed components and documentation impact graph. Explore nodes and their relationships to understand which components may be affected by repository changes.",
      },
      {
        question: "Step 7 — Review AI suggestions",
        answer:
          "Read the generated documentation suggestions and examine their supporting evidence. Use the available review controls when presented. Check review history for recorded decisions.",
      },
      {
        question: "Do I need to upload a ZIP after connecting GitHub?",
        answer:
          "No. The GitHub workflow imports the repository through the GitHub integration. You can use the imported project version for the available SynCode analysis workflow.",
      },
      {
        question: "What happens if GitHub import fails?",
        answer:
          "Check that the repository URL is correct, that the GitHub App has access to the repository, and that the selected SynCode project is configured for GitHub. Read the error returned by the import operation.",
      },
    ],
  },
  {
    title: "Getting Started",
    icon: BookOpen,
    description: "Learn the basic workflow of SynCode.",
    topics: [
      {
        question: "What is SynCode?",
        answer:
          "SynCode is a repository intelligence platform designed to help developers understand code changes, documentation impact, repository performance, and GitHub integration.",
      },
      {
        question: "What should I do after logging in?",
        answer:
          "Open Overview to access your workspace. Create or select a project from Projects, add its source code, and explore the available Documentation, Performance, and GitHub features.",
      },
      {
        question: "Can I work with multiple projects?",
        answer:
          "Yes. You can create and manage multiple projects and select the relevant project in the workspace sections.",
      },
    ],
  },
  {
    title: "Project Management",
    icon: Boxes,
    description: "Understand projects, uploads, and versions.",
    topics: [
      {
        question: "How do I create a project?",
        answer:
          "Open Projects and use the project creation option. Enter the required project details and select the appropriate source type.",
      },
      {
        question: "What are project versions?",
        answer:
          "Versions represent different uploaded or imported states of a project. They allow SynCode to examine changes between different states.",
      },
      {
        question: "Why are versions important?",
        answer:
          "Version comparisons help identify modified components and provide the context required for change-based analysis.",
      },
    ],
  },
  {
    title: "Documentation Intelligence",
    icon: FileText,
    description: "Understand documentation analysis and its results.",
    topics: [
      {
        question: "What does Documentation Intelligence do?",
        answer:
          "Documentation Intelligence examines repository changes and helps identify documentation that may be affected by those changes.",
      },
      {
        question: "What are changed components?",
        answer:
          "Changed components are code elements identified as modified between the selected project versions.",
      },
      {
        question: "What is documentation impact analysis?",
        answer:
          "It examines relationships between changed code components and documentation so that potentially affected documentation can be identified.",
      },
      {
        question: "Why should I examine the analysis results?",
        answer:
          "The results help you understand which repository changes may affect documentation and which suggestions may need review.",
      },
    ],
  },
  {
    title: "Documentation Impact Graph",
    icon: Network,
    description: "Learn how to interpret the impact graph.",
    topics: [
      {
        question: "What does the impact graph show?",
        answer:
          "The impact graph visualizes relationships between repository components and helps you understand how changes may affect connected components and documentation.",
      },
      {
        question: "What are nodes and edges?",
        answer:
          "Nodes represent elements in the graph, such as code components or documentation references. Edges represent relationships between those elements.",
      },
      {
        question: "How do I explore the graph?",
        answer:
          "Use the graph controls to zoom, fit the graph into the available area, and explore its nodes. Select a node to inspect its available details.",
      },
      {
        question: "Why does the graph contain many nodes?",
        answer:
          "The graph can include directly changed components and other components connected through repository dependencies.",
      },
    ],
  },
  {
    title: "AI Suggestions and Review History",
    icon: ClipboardCheck,
    description: "Understand generated suggestions and review decisions.",
    topics: [
      {
        question: "What are AI documentation suggestions?",
        answer:
          "These are proposed documentation changes generated from the available repository and documentation analysis context. They should be reviewed before being used.",
      },
      {
        question: "How should I review a suggestion?",
        answer:
          "Read the proposed change, compare it with the relevant code evidence, and use the available review controls when they are displayed.",
      },
      {
        question: "What is review history?",
        answer:
          "Review history provides a record of previous documentation review activity associated with a project analysis.",
      },
      {
        question: "Does an AI suggestion automatically change my source code?",
        answer:
          "No. A documentation suggestion is a proposal for review. Do not assume generated content has been applied to your repository.",
      },
    ],
  },
  {
    title: "Performance Monitoring",
    icon: ChartNoAxesCombined,
    description: "Understand metrics, comparisons, and regressions.",
    topics: [
      {
        question: "What is the Performance section?",
        answer:
          "The Performance section presents repository performance information available for the selected project and its versions.",
      },
      {
        question: "How do I compare versions?",
        answer:
          "Open Performance, select a project, and use the version comparison controls to examine the available metrics between versions.",
      },
      {
        question: "What is regression monitoring?",
        answer:
          "Regression monitoring helps identify performance changes that cross configured thresholds. Review the displayed measurements and status before drawing conclusions.",
      },
      {
        question: "Why might performance metrics differ between versions?",
        answer:
          "Metrics can change because of modifications in the code, execution conditions, or other factors affecting the measurement.",
      },
    ],
  },
  {
    title: "GitHub Integration",
    icon: GitBranch,
    description: "Connect GitHub and work with repositories.",
    topics: [
      {
        question: "How do I connect GitHub?",
        answer:
          "Open GitHub in the SynCode workspace and use the connection option. Follow the GitHub App installation and authorization flow.",
      },
      {
        question: "What does repository import do?",
        answer:
          "Repository import retrieves the selected repository through the GitHub integration and creates a project version in SynCode.",
      },
      {
        question: "Does disconnecting GitHub delete my repository?",
        answer:
          "Uninstalling the SynCode GitHub App revokes its access. It does not delete your GitHub repositories or your SynCode projects.",
      },
      {
        question: "Why can publishing fail?",
        answer:
          "Publishing depends on the required GitHub connection, repository access, and an eligible review. Check the displayed error and verify the relevant permissions.",
      },
    ],
  },
  {
    title: "Frequently Asked Questions",
    icon: CircleHelp,
    description: "Answers to common questions about the workspace.",
    topics: [
      {
        question: "Why is a section showing no data?",
        answer:
          "Check whether you have selected the correct project and whether the project contains the versions or analysis results required by that section.",
      },
      {
        question: "Why do I need to select a project again?",
        answer:
          "Some project selections are maintained only for the current page session. Refreshing the browser may reset the selection.",
      },
      {
        question: "Can I use SynCode without GitHub?",
        answer:
          "Yes. You can use the project workflow with uploaded source code. GitHub Integration is an additional way to import and work with repositories.",
      },
    ],
  },
];

export default function Help() {
  const [searchTerm, setSearchTerm] = useState("");
  const [openSections, setOpenSections] = useState({});
  const [darkMode, setDarkMode] = useState(
    () => document.documentElement.dataset.theme === "dark"
  );

  // Follow SynCode's theme setting instead of the computer's system theme.
  useEffect(() => {
    const root = document.documentElement;

    const observer = new MutationObserver(() => {
      setDarkMode(root.dataset.theme === "dark");
    });

    observer.observe(root, {
      attributes: true,
      attributeFilter: ["data-theme"],
    });

    return () => observer.disconnect();
  }, []);

  const theme = darkMode
    ? {
        heading: "text-[#EDF4F0]",
        muted: "text-[#B1C1B9]",
        subtle: "text-[#91A69A]",
        card: "bg-[#1D2925] border-[#34463E]",
        cardHover: "hover:bg-[#30443A]",
        iconBg: "bg-[#345D4D]",
        iconColor: "text-[#A9D9C3]",
        question: "text-[#A9D9C3] hover:text-[#C5E9D8]",
        answerBorder: "border-[#34463E]",
        search:
          "border-[#496458] bg-[#293C34] text-[#EDF4F0] placeholder:text-[#91A69A] focus:border-[#58B99B]",
        accent: "text-[#58B99B]",
        empty: "border-[#34463E] bg-[#1D2925]",
      }
    : {
        heading: "text-[#26332F]",
        muted: "text-[#69756F]",
        subtle: "text-[#839088]",
        card: "bg-white border-[#E3E8E1]",
        cardHover: "hover:bg-[#EDF4EF]",
        iconBg: "bg-[#DCEDE4]",
        iconColor: "text-[#168C78]",
        question: "text-[#286B59] hover:text-[#168C78]",
        answerBorder: "border-[#E3E8E1]",
        search:
          "border-[#DCE5DE] bg-white text-[#26332F] placeholder:text-[#839088] focus:border-[#168C78]",
        accent: "text-[#168C78]",
        empty: "border-[#DCE5DE] bg-white",
      };

  const filteredSections = helpSections
    .map((section) => ({
      ...section,
      topics: section.topics.filter((topic) => {
        const searchText =
          `${section.title} ${section.description} ${topic.question} ${topic.answer}`.toLowerCase();

        return searchText.includes(searchTerm.toLowerCase());
      }),
    }))
    .filter((section) => section.topics.length > 0);

  function toggleSection(title) {
    setOpenSections((current) => ({
      ...current,
      [title]: !current[title],
    }));
  }

  return (
    <div className="space-y-7">
      <div>
        <p className={`mb-2 text-xs font-bold uppercase tracking-[0.16em] ${theme.accent}`}>
          SYNCode SUPPORT
        </p>

        <h1 className={`text-3xl font-extrabold tracking-tight ${theme.heading}`}>
          Help Center
        </h1>

        <p className={`mt-2 max-w-2xl text-sm leading-6 ${theme.muted}`}>
          Explore project workflows, understand workspace features, and find
          answers to common questions.
        </p>
      </div>

      <div className="relative">
        <Search
          size={18}
          className={`absolute left-4 top-1/2 -translate-y-1/2 ${theme.subtle}`}
        />

        <input
          type="text"
          value={searchTerm}
          onChange={(event) => setSearchTerm(event.target.value)}
          placeholder="Search help topics..."
          className={`w-full rounded-2xl border py-3.5 pl-12 pr-4 text-sm outline-none transition focus:ring-2 focus:ring-[#168C78]/10 ${theme.search}`}
        />
      </div>

      <div className="space-y-3">
        {filteredSections.length > 0 ? (
          filteredSections.map((section) => {
            const Icon = section.icon;
            const isOpen = Boolean(openSections[section.title]);

            return (
              <section
                key={section.title}
                className={`overflow-hidden rounded-2xl border shadow-sm ${theme.card}`}
              >
                <button
                  type="button"
                  onClick={() => toggleSection(section.title)}
                  aria-expanded={isOpen}
                  className={`flex w-full items-center gap-4 px-5 py-5 text-left transition md:px-6 ${theme.cardHover}`}
                >
                  <div
                    className={`flex h-11 w-11 shrink-0 items-center justify-center rounded-xl ${theme.iconBg} ${theme.iconColor}`}
                  >
                    <Icon size={21} />
                  </div>

                  <div className="min-w-0 flex-1">
                    <h2 className={`text-sm font-bold md:text-base ${theme.heading}`}>
                      {section.title}
                    </h2>

                    <p className={`mt-1 text-xs leading-5 ${theme.muted}`}>
                      {section.description}
                    </p>
                  </div>

                  <span className={`shrink-0 text-xs font-medium ${theme.subtle}`}>
                    {section.topics.length} topics
                  </span>

                  <ChevronDown
                    size={19}
                    className={`shrink-0 transition-transform duration-200 ${theme.subtle} ${
                      isOpen ? "rotate-180" : ""
                    }`}
                  />
                </button>

                {isOpen && (
                  <div className={`border-t px-5 py-2 md:px-6 ${theme.answerBorder}`}>
                    {section.topics.map((topic) => (
                      <details
                        key={topic.question}
                        className={`group border-b last:border-b-0 ${theme.answerBorder}`}
                      >
                        <summary
                          className={`flex cursor-pointer list-none items-center justify-between gap-4 py-4 text-sm font-semibold transition marker:hidden ${theme.question}`}
                        >
                          <span>{topic.question}</span>

                          <ChevronDown
                            size={16}
                            className="shrink-0 transition-transform duration-200 group-open:rotate-180"
                          />
                        </summary>

                        <div className={`pb-4 pr-5 text-sm leading-7 ${theme.muted}`}>
                          {topic.answer}
                        </div>
                      </details>
                    ))}
                  </div>
                )}
              </section>
            );
          })
        ) : (
          <div className={`rounded-2xl border border-dashed px-6 py-12 text-center ${theme.empty}`}>
            <Search
              size={25}
              className={`mx-auto mb-3 ${theme.subtle}`}
            />

            <h3 className={`text-sm font-bold ${theme.heading}`}>
              No matching topics found
            </h3>

            <p className={`mt-2 text-xs ${theme.muted}`}>
              Try another search term.
            </p>
          </div>
        )}
      </div>

      <p className={`text-center text-xs ${theme.subtle}`}>
        Select a section to expand it, then select a question to view its answer.
      </p>
    </div>
  );
}
