import { useState, useRef } from "react";
import axios from "axios";

const API = import.meta.env.VITE_API_URL || "http://127.0.0.1:8000";

function InputBar({

    input,
    setInput,
    sendMessage,
    uploadPDF,
    isLoading,
    loadPapers,
    setSelectedPaper

}) {

    const [url, setUrl] = useState("");
    const [showMenu, setShowMenu] = useState(false);

    const fileInputRef = useRef(null);

    // ==========================================
    // ADD PDF FROM URL
    // ==========================================

    const uploadURL = async () => {

        if (!url.trim()) return;

        try {

            const response = await axios.post(

                `${API}/add-url`,

                {
                    url: url.trim()
                }

            );

            alert(response.data.message);

await loadPapers();

setSelectedPaper(response.data.filename);

setUrl("");

setShowMenu(false);

        }

        catch (error) {

            alert(

                error?.response?.data?.message ||

                "URL upload failed."

            );

        }

    };

    return (

        <div className="input-area">

            {/* ========================== */}
            {/* ATTACHMENT MENU */}
            {/* ========================== */}

            <div
                style={{
                    position: "relative"
                }}
            >

                <button

                    className="attach-button"

                    disabled={isLoading}

                    onClick={() =>

                        setShowMenu(!showMenu)

                    }

                >

                    +

                </button>

                {

                    showMenu && (

                        <div

                            style={{

                                position: "absolute",

                                bottom: "60px",

                                left: 0,

                                width: "330px",

                                background: "#202123",

                                border: "1px solid #444",

                                borderRadius: "12px",

                                padding: "15px",

                                zIndex: 999,

                                display: "flex",

                                flexDirection: "column",

                                gap: "12px"

                            }}

                        >

                            {/* Hidden File Picker */}

                            <input

                                ref={fileInputRef}

                                type="file"

                                accept=".pdf"

                                style={{

                                    display: "none"

                                }}

                                onChange={(e) => {

                                    uploadPDF(e);

                                    setShowMenu(false);

                                }}

                            />

                            {/* Upload Button */}

                            <button

                                className="toolbar-button"

                                onClick={() =>

                                    fileInputRef.current.click()

                                }

                            >

                                📄 Upload PDF

                            </button>

                            <hr
                                style={{
                                    border: "none",
                                    borderTop: "1px solid #444"
                                }}
                            />

                            <input

                                placeholder="Paste direct PDF URL..."

                                value={url}

                                onChange={(e) =>

                                    setUrl(e.target.value)

                                }

                                style={{

                                    padding: "10px",

                                    borderRadius: "8px",

                                    border: "none"

                                }}

                            />

                            <button

                                className="toolbar-button"

                                onClick={uploadURL}

                            >

                                🔗 Add PDF from URL

                            </button>

                        </div>

                    )

                }

            </div>

            {/* ========================== */}
            {/* CHAT INPUT */}
            {/* ========================== */}

            <input

                className="chat-input"

                placeholder={

                    isLoading

                        ? "Generating response..."

                        : "Ask a question about your research papers..."

                }

                value={input}

                disabled={isLoading}

                onChange={(e) =>

                    setInput(e.target.value)

                }

                onKeyDown={(e) => {

                    if (

                        e.key === "Enter" &&

                        !isLoading

                    ) {

                        sendMessage();

                    }

                }}

            />

            {/* ========================== */}
            {/* SEND */}
            {/* ========================== */}

            <button

                className="send-button"

                disabled={isLoading}

                onClick={sendMessage}

            >

                {

                    isLoading

                        ? "..."

                        : "↑"

                }

            </button>

        </div>

    );

}

export default InputBar;