function WelcomeScreen() {

    return (

        <div className="welcome-screen">

            <div className="welcome-icon">

                🧠

            </div>

            <h1>

                Welcome to Research Memory Assistant

            </h1>

            <p>

                Upload research papers, ask questions, retrieve knowledge with RAG, and use persistent long-term memory.

            </p>

            <div className="feature-grid">

                <div className="feature-card">

                    📄

                    <h3>Upload Papers</h3>

                    <p>

                        Upload and index PDF research papers into your searchable library.

                    </p>

                </div>

                <div className="feature-card">

                    🔍

                    <h3>Ask Questions</h3>

                    <p>

                        Ask questions and receive grounded answers from your selected research papers.

                    </p>

                </div>

                <div className="feature-card">

                    🧠

                    <h3>Long-Term Memory</h3>

                    <p>

                        Store important user information and recall it naturally across conversations.

                    </p>

                </div>

                <div className="feature-card">

                    🤖

                    <h3>AI Research Assistant</h3>

                    <p>

                        Combine research paper retrieval with persistent memory for contextual conversations.

                    </p>

                </div>

            </div>

        </div>

    );

}

export default WelcomeScreen;