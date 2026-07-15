import { useEffect, useRef } from "react";
import ReactMarkdown from "react-markdown";

import Header from "./Header";
import WelcomeScreen from "./WelcomeScreen";

function ChatWindow({

    messages = [],

    isLoading

}) {

    const bottomRef = useRef(null);

    // ==========================================
    // AUTO SCROLL
    // ==========================================

    useEffect(() => {

        bottomRef.current?.scrollIntoView({

            behavior: "smooth",

            block: "end"

        });

    }, [messages, isLoading]);

    return (

        <div

            className="main"

            style={{

                flex: 1,

                display: "flex",

                flexDirection: "column",

                overflow: "hidden"

            }}

        >

            <Header />

            <div

                className="messages"

                style={{

                    flex: 1,

                    overflowY: "auto",

                    padding: "30px"

                }}

            >

                {!messages.length && !isLoading && (

                    <WelcomeScreen />

                )}

                {messages.map((msg, index) => (

                    <div

                        key={`${msg.role}-${index}`}

                        className={

                            msg.role === "user"

                                ? "user-container"

                                : "assistant-container"

                        }

                    >

                        <div className="sender">

                            {

                                msg.role === "user"

                                    ? "👤 You"

                                    : "🤖 Research Assistant"

                            }

                        </div>

                        <div

                            className={

                                msg.role === "user"

                                    ? "user-message"

                                    : "assistant-message"

                            }

                        >

                            <ReactMarkdown>

                                {msg.content || ""}

                            </ReactMarkdown>

                        </div>

                    </div>

                ))}

                {isLoading && (

                    <div className="assistant-container">

                        <div className="sender">

                            🤖 Research Assistant

                        </div>

                        <div className="assistant-message">

                            <div className="typing-indicator">

                                <span>●</span>

                                <span>●</span>

                                <span>●</span>

                            </div>

                        </div>

                    </div>

                )}

                <div ref={bottomRef} />

            </div>

        </div>

    );

}

export default ChatWindow;