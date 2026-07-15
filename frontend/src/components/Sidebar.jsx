function Sidebar({

    papers,

    selectedPaper,

    setSelectedPaper,

    selectedPapers,

    setSelectedPapers,

    comparePapers,

    conversations,

    loadChat,

    newChat

}) {

    // ==========================================
    // TOGGLE PAPER SELECTION
    // ==========================================

    const togglePaper = (paper) => {

        if (selectedPapers.includes(paper)) {

            setSelectedPapers(

                selectedPapers.filter(

                    p => p !== paper

                )

            );

        }

        else {

            setSelectedPapers(

                [...selectedPapers, paper]

            );

        }

    };

    return (

        <div className="sidebar">

            <button

                className="new-chat"

                onClick={newChat}

            >

                + New Chat

            </button>

            {/* ==========================
                CONVERSATIONS
            ========================== */}

            <h3

                style={{

                    padding: "15px 15px 5px"

                }}

            >

                💬 Chats

            </h3>

            {

                conversations.length === 0 ? (

                    <p

                        style={{

                            paddingLeft: "15px",

                            color: "#888"

                        }}

                    >

                        No conversations

                    </p>

                ) : (

                    conversations.map(chat => (

                        <div

                            key={chat.id}

                            className="chat-item"

                            onClick={() =>

                                loadChat(chat.id)

                            }

                            style={{

                                cursor: "pointer",

                                padding: "10px",

                                margin: "8px",

                                background: "#262626",

                                borderRadius: "8px"

                            }}

                        >

                            💬 {chat.title}

                        </div>

                    ))

                )

            }

            {/* ==========================
                SELECTED PAPER
            ========================== */}

            <div

                style={{

                    padding: "15px",

                    color: "#999"

                }}

            >

                <strong>

                    Selected Paper

                </strong>

                <br />

                {

                    selectedPaper

                        ? `📄 ${selectedPaper}`

                        : "None"

                }

            </div>

            {/* ==========================
                PAPERS
            ========================== */}

            <h3

                style={{

                    paddingLeft: "15px"

                }}

            >

                📚 Papers

            </h3>

            {

                papers.length === 0 ? (

                    <p

                        style={{

                            paddingLeft: "15px",

                            color: "#888"

                        }}

                    >

                        No papers uploaded

                    </p>

                ) : (

                    papers.map((paper) => (

                        <div

                            key={paper}

                            style={{

                                margin: "8px",

                                padding: "10px",

                                background:

                                    selectedPaper === paper

                                        ? "#3b82f6"

                                        : "#2b2b2b",

                                borderRadius: "10px"

                            }}

                        >

                            <div

                                onClick={() =>

                                    setSelectedPaper(paper)

                                }

                                style={{

                                    cursor: "pointer",

                                    marginBottom: "8px"

                                }}

                            >

                                {

                                    selectedPaper === paper

                                        ? "✅ "

                                        : "📄 "

                                }

                                {paper}

                            </div>

                            <label

                                style={{

                                    fontSize: "13px",

                                    cursor: "pointer"

                                }}

                            >

                                <input

                                    type="checkbox"

                                    checked={

                                        selectedPapers.includes(paper)

                                    }

                                    onChange={() =>

                                        togglePaper(paper)

                                    }

                                />

                                {" "}Compare

                            </label>

                        </div>

                    ))

                )

            }

            {/* ==========================
                COMPARE
            ========================== */}

            <button

                onClick={comparePapers}

                disabled={

                    selectedPapers.length < 2

                }

                style={{

                    margin: "15px",

                    width: "calc(100% - 30px)",

                    padding: "10px",

                    background:

                        selectedPapers.length >= 2

                            ? "#16a34a"

                            : "#555",

                    color: "white",

                    border: "none",

                    borderRadius: "8px",

                    cursor:

                        selectedPapers.length >= 2

                            ? "pointer"

                            : "not-allowed"

                }}

            >

                Compare Papers

            </button>

        </div>

    );

}

export default Sidebar;