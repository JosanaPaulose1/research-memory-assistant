import "./App.css";
import { useState, useEffect } from "react";
import axios from "axios";

import Sidebar from "./components/Sidebar";
import ChatWindow from "./components/ChatWindow";
import InputBar from "./components/InputBar";
import MemoryPanel from "./components/MemoryPanel";

const API = import.meta.env.VITE_API_URL || "http://127.0.0.1:8000";

// ==========================================
// USER ID (fix for the "single shared memory pool" gap)
// ==========================================
// A random ID is generated once per browser and stored in
// localStorage, so it persists across sessions/reloads for the same
// user, but is different for every new browser/device -- which is
// enough to stop different test users (or real participants) from
// colliding in the same memory pool, without needing a full login
// system. Documented limitation: clearing browser storage, or using
// a different browser/device, creates a "new" user with no shared
// history -- this is a lightweight scoping mechanism, not
// authentication.
function getUserId() {
    let id = localStorage.getItem("userId");
    if (!id) {
        id = crypto.randomUUID();
        localStorage.setItem("userId", id);
    }
    return id;
}

function App() {

    // ==========================================
    // STATES
    // ==========================================

    const [userId] = useState(getUserId);

    const [messages, setMessages] = useState([]);
    const [input, setInput] = useState("");

    const [papers, setPapers] = useState([]);
    const [selectedPaper, setSelectedPaper] = useState("");


    const [isLoading, setIsLoading] = useState(false);

    const [useMemory, setUseMemory] = useState(true);

    const [selectedPapers, setSelectedPapers] = useState([]);

    const [conversations, setConversations] = useState([]);
    const [showMenu, setShowMenu] = useState(false);

    // ==========================================
    // LOAD PAPERS
    // ==========================================

    const loadPapers = async () => {

        try {

            const response = await axios.get(
                `${API}/papers`
            );

            setPapers(response.data);

        }

        catch (error) {

            console.error(error);

        }

    };

    // ==========================================
    // LOAD CONVERSATIONS
    // ==========================================

    const loadConversations = async () => {

        try {

            const response = await axios.get(
                `${API}/conversations`
            );

            setConversations(response.data);

        }

        catch (error) {

            console.error(error);

        }

    };

    // ==========================================
    // LOAD CHAT
    // ==========================================

    const loadChat = async (id) => {

        try {

            const response = await axios.get(

                `${API}/conversation/${id}`

            );

            if (response.data) {

                setMessages(

                    response.data.messages || []

                );

            }

        }

        catch (error) {

            console.error(error);

        }

    };

    // ==========================================
    // NEW CHAT
    // ==========================================

    const newChat = () => {

        setMessages([]);

        setSelectedPaper("");

        localStorage.removeItem("currentChat");

    };

    // ==========================================
    // LOAD ON START
    // ==========================================

    useEffect(() => {

        loadPapers();

        loadConversations();

    }, []);

    // ==========================================
    // RESTORE CURRENT CHAT
    // ==========================================

    useEffect(() => {

        const saved = localStorage.getItem(

            "currentChat"

        );

        if (saved) {

            setMessages(

                JSON.parse(saved)

            );

        }

    }, []);

    // ==========================================
    // SAVE CHAT
    // ==========================================

    useEffect(() => {

        if (messages.length === 0) return;

        localStorage.setItem(

            "currentChat",

            JSON.stringify(messages)

        );

    }, [messages]);
    
  // ==========================================
    // SEND MESSAGE
    // ==========================================

    const sendMessage = async () => {

        if (!input.trim()) return;

        const text = input.trim();

        const userMessage = {

            role: "user",

            content: text

        };

        setInput("");

        setIsLoading(true);

        try {

            const response = await axios.post(

                `${API}/chat`,

                {

                    message: text,

                    paper: selectedPaper,

                    use_memory: useMemory,

                    user_id: userId

                }

            );

            const updatedMessages = [

                ...messages,

                userMessage,

                {

                    role: "assistant",

                    content: response.data.answer

                }

            ];

            setMessages(updatedMessages);
            localStorage.setItem(
    "currentChat",
    JSON.stringify(updatedMessages)
);

            await axios.post(

                `${API}/conversation`,

                {

                    messages: updatedMessages

                }

            );

            loadConversations();

        }

        catch (error) {

            console.error(error);

            setMessages([

                ...messages,

                userMessage,

                {

                    role: "assistant",

                    content:

                        error?.response?.data?.answer ||

                        error?.response?.data?.message ||

                        "Backend connection failed."

                }

            ]);

        }

        finally {

            setIsLoading(false);

        }

    };

    // ==========================================
    // UPLOAD PDF
    // ==========================================

    const uploadPDF = async (event) => {

        const file = event.target.files[0];

        if (!file) return;

        const formData = new FormData();

        formData.append(

            "file",

            file

        );

        try {

            const response = await axios.post(

                `${API}/upload-pdf`,

                formData

            );

            alert(

                `Uploaded ${response.data.filename}\nChunks: ${response.data.chunks}`

            );

            loadPapers();
            setSelectedPaper(response.data.filename);
            setShowMenu(false);

        }

        catch (error) {

            console.error(error);

            alert(

                error?.response?.data?.message ||

                "Upload failed."

            );

        }

    };

    // ==========================================
    // COMPARE PAPERS
    // ==========================================

    const comparePapers = async () => {

    if (selectedPapers.length < 2) {

        alert("Please select at least two papers.");

        return;

    }

    setIsLoading(true);

    const comparePrompt =
        `Compare the following research papers:\n\n${selectedPapers.join("\n")}`;

    try {

        const response = await axios.post(

            `${API}/compare`,

            {

                papers: selectedPapers,

                question: comparePrompt

            }

        );

        const updatedMessages = [

            ...messages,

            {

                role: "user",

                content: comparePrompt

            },

            {

                role: "assistant",

                content: response.data.answer

            }

        ];

        setMessages(updatedMessages);

        localStorage.setItem(
            "currentChat",
            JSON.stringify(updatedMessages)
        );

        await axios.post(

            `${API}/conversation`,

            {

                messages: updatedMessages

            }

        );

        loadConversations();

    }

    catch (error) {

        console.error(error);

        alert(

            error?.response?.data?.answer ||

            error?.response?.data?.detail ||

            error.message ||

            "Comparison failed."

        );

    }

    finally {

        setIsLoading(false);

    }

};
    // ==========================================
    // UI
    // ==========================================

    return (

        <div className="app">

            <Sidebar

                papers={papers}

                selectedPaper={selectedPaper}

                setSelectedPaper={setSelectedPaper}

                selectedPapers={selectedPapers}

                setSelectedPapers={setSelectedPapers}

                comparePapers={comparePapers}

                conversations={conversations}

                loadChat={loadChat}

                newChat={newChat}

            />

            <div

                style={{

                    display: "flex",

                    flex: 1,

                    overflow: "hidden"

                }}

            >

                <div

                    style={{

                        display: "flex",

                        flexDirection: "column",

                        flex: 1

                    }}

                >

                    {/* ======================================
                        MEMORY TOGGLE
                    ====================================== */}

                    <div

                        style={{

                            padding: "10px 20px",

                            background: "#171717",

                            color: "white",

                            display: "flex",

                            justifyContent: "flex-end",

                            alignItems: "center",

                            gap: "10px",

                            borderBottom: "1px solid #333"

                        }}

                    >

                        <span>🧠 Memory</span>

                        <button

                            onClick={() =>

                                setUseMemory(!useMemory)

                            }

                            style={{

                                background:

                                    useMemory

                                        ? "#22c55e"

                                        : "#ef4444",

                                color: "white",

                                border: "none",

                                padding: "8px 14px",

                                borderRadius: "20px",

                                cursor: "pointer"

                            }}

                        >

                            {

                                useMemory

                                    ? "ON"

                                    : "OFF"

                            }

                        </button>

                    </div>

                    {/* ======================================
                        CHAT WINDOW
                    ====================================== */}

                    <ChatWindow

                        messages={messages}

                        isLoading={isLoading}

                    />

                    {/* ======================================
                        INPUT BAR
                    ====================================== */}

                    <InputBar

    input={input}

    setInput={setInput}

    sendMessage={sendMessage}

    uploadPDF={uploadPDF}

    isLoading={isLoading}

    loadPapers={loadPapers}

    setSelectedPaper={setSelectedPaper}

/>

                </div>

                {/* ======================================
                    MEMORY PANEL
                ====================================== */}

                <div

                    style={{

                        width: "320px",

                        borderLeft: "1px solid #333",

                        background: "#1e1e1e",

                        overflowY: "auto"

                    }}

                >

                    <MemoryPanel />

                </div>

            </div>

        </div>

    );

}

export default App;