import { useEffect, useState } from "react";

const API = import.meta.env.VITE_API_URL || "http://127.0.0.1:8000";

function MemoryPanel() {

    const [memories, setMemories] = useState([]);
    const [loading, setLoading] = useState(false);

    // ==========================================
    // LOAD MEMORIES
    // ==========================================

    const loadMemory = async () => {

        try {

            const response = await fetch(`${API}/memory`);

            const data = await response.json();

            if (data.status === "success") {

                const memoryData = data.memories.map((memory, index) => ({

                    text: memory,

                    meta: data.metadata[index] || {}

                }));

                setMemories(memoryData);

            }

        }

        catch (error) {

            console.error(error);

        }

    };

    // ==========================================
    // DELETE MEMORY
    // ==========================================

    const deleteMemory = async (memory) => {

        const confirmDelete = window.confirm(
            "Delete this memory?"
        );

        if (!confirmDelete) return;

        setLoading(true);

        try {

            await fetch(

                `${API}/memory?memory=${encodeURIComponent(memory)}`,

                {

                    method: "DELETE"

                }

            );

            await loadMemory();

        }

        catch (error) {

            console.error(error);

        }

        finally {

            setLoading(false);

        }

    };

    // ==========================================
    // LOAD ON START
    // ==========================================

    useEffect(() => {

        loadMemory();

    }, []);

    // ==========================================
    // UI
    // ==========================================

    return (

        <div

            style={{

                padding: "20px",

                color: "white"

            }}

        >

            <h2

                style={{

                    marginBottom: "20px",

                    textAlign: "center"

                }}

            >

                🧠 Long-Term Memory

            </h2>

            <div

                style={{

                    color: "#999",

                    marginBottom: "20px",

                    textAlign: "center",

                    fontSize: "13px"

                }}

            >

                Stored Memories: {memories.length}

            </div>

            {

                memories.length === 0 ? (

                    <div

                        style={{

                            textAlign: "center",

                            color: "#777"

                        }}

                    >

                        No memories stored.

                    </div>

                ) : (

                    memories.map((item, index) => (

                        <div

                            key={`${item.text}-${index}`}

                            style={{

                                background: "#252525",

                                padding: "14px",

                                borderRadius: "12px",

                                marginBottom: "15px",

                                border: "1px solid #333"

                            }}

                        >

                            <div

                                style={{

                                    color: "#60a5fa",

                                    fontWeight: "bold",

                                    marginBottom: "8px"

                                }}

                            >

                                {item.meta?.category || "Memory"}

                            </div>

                            <div

                                style={{

                                    color: "white",

                                    lineHeight: "1.6"

                                }}

                            >

                                {item.text}

                            </div>

                            <div

                                style={{

                                    color: "#888",

                                    fontSize: "12px",

                                    marginTop: "8px"

                                }}

                            >

                                Importance: {

                                    item.meta?.importance === 5

                                        ? "High"

                                        : item.meta?.importance === 3

                                        ? "Medium"

                                        : "Low"

                                }

                            </div>

                            {

                                item.meta?.created_at && (

                                    <div

                                        style={{

                                            color: "#777",

                                            fontSize: "12px",

                                            marginTop: "4px"

                                        }}

                                    >

                                        Created: {

                                            new Date(

                                                item.meta.created_at

                                            ).toLocaleString()

                                        }

                                    </div>

                                )

                            }

                            <div

                                style={{

                                    display: "flex",

                                    justifyContent: "flex-end",

                                    marginTop: "12px"

                                }}

                            >

                                <button

                                    disabled={loading}

                                    onClick={() =>

                                        deleteMemory(item.text)

                                    }

                                    style={{

                                        background: "#dc2626",

                                        color: "white",

                                        border: "none",

                                        borderRadius: "6px",

                                        padding: "6px 12px",

                                        cursor: "pointer"

                                    }}

                                >

                                    🗑 Delete

                                </button>

                            </div>

                        </div>

                    ))

                )

            }

        </div>

    );

}

export default MemoryPanel;