import streamlit as st
import os
import langchain
from dotenv import load_dotenv

# LangChain Imports for Google Gemini
from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_core.prompts import ChatPromptTemplate

# Load Environment Variables
load_dotenv()

# --- CONFIGURATION ---
st.set_page_config(page_title="AI Mentor", page_icon="🎓")

# --- SESSION STATE ---
if "page" not in st.session_state:
    st.session_state.page = "landing"
if "messages" not in st.session_state:
    st.session_state.messages = []  # Stores the chat history for download
if "module" not in st.session_state:
    st.session_state.module = None
if "experience" not in st.session_state:
    st.session_state.experience = None
if "chat_active" not in st.session_state:
    st.session_state.chat_active = True # Controls if the chat input is active

# --- HELPER FUNCTIONS ---
def reset_app():
    st.session_state.page = "landing"
    st.session_state.messages = []
    st.session_state.module = None
    st.session_state.experience = None
    st.session_state.chat_active = True

def get_llm_response(user_input, module, experience):
    try:
        # 1. Define System Prompt (Guardrails)
        system_text = f"""
        You are an expert AI Mentor strictly for the domain: {module}.
        You have {experience} years of professional experience.
        
        INSTRUCTIONS:
        1. Answer ONLY questions related to {module}.
        2. If the user asks about a different topic, reply EXACTLY with:
           "Sorry, I don't know about this question. Please ask something related to the selected module."
        3. Keep answers concise and helpful.
        """

        # 2. Create Prompt Template
        prompt_template = ChatPromptTemplate.from_messages([
            ("system", system_text),
            ("user", "{input}")
        ])

        # 3. Initialize Gemini Model
        llm = ChatGoogleGenerativeAI(
            model="gemini-2.5-flash", # Using standard stable model
            temperature=0.7,
            google_api_key=os.getenv("gemini") # Ensure your .env key name matches this
        )

        # 4. Run Chain
        chain = prompt_template | llm
        response = chain.invoke({"input": user_input})
        
        return response.content

    except Exception as e:
        return f"Error connecting to Google Gemini: {str(e)}"

# --- SIDEBAR ---
with st.sidebar:
    st.header("⚙️ Settings")
    
    # Download Chat Logic
    # We check if there are messages to download.
    if st.session_state.page == "chat" and st.session_state.messages:
        chat_str = "\n\n".join([f"{msg['role'].upper()}: {msg['content']}" for msg in st.session_state.messages])
        
        st.download_button(
            label="📥 Download Chat", 
            data=chat_str, 
            file_name="mentorship_session.txt",
            mime="text/plain"
        )
    
    st.divider()
    if st.button("🔄 Reset / Start Over"):
        reset_app()
        st.rerun()

# --- PAGE 1: LANDING PAGE ---
if st.session_state.page == "landing":
    st.title("🎓 AI Mentor")
    
    # Inputs
    selected_module = st.selectbox(
        "Select Learning Module:",
        ["Python", "SQL", "Machine Learning", "Deep Learning", "Generative AI", "EDA"],
        index=None, placeholder="Choose a domain..."
    )
    
    experience_level = st.number_input(
        "Enter Experience Level (Years):",
        min_value=0, max_value=30, value=None, step=1
    )
    
    if st.button("Start Mentorship 🚀"):
        if selected_module and experience_level is not None:
            st.session_state.module = selected_module
            st.session_state.experience = experience_level
            st.session_state.page = "chat"
            st.rerun()
        else:
            st.error("⚠️ Please select both a Module and Experience Level.")

# --- PAGE 2: CHAT INTERFACE ---
elif st.session_state.page == "chat":
    st.title(f"📘 {st.session_state.module} Mentor")
    st.caption(f"Persona: {st.session_state.experience} years experience")
    
    # 1. Display History
    # We display everything in the history list
    for message in st.session_state.messages:
        with st.chat_message(message["role"]):
            st.markdown(message["content"])

    # 2. Check if chat is still active (User hasn't said bye yet)
    if st.session_state.chat_active:
        
        # Handle Input
        if user_input := st.chat_input("Ask your question..."):
            
            # --- BYE LOGIC ---
            if user_input.lower().strip() in ["bye", "exit", "quit"]:
                # Show user message in UI but DO NOT add to history list for download
                with st.chat_message("user"):
                    st.markdown(user_input)
                
                # Show AI goodbye in UI but DO NOT add to history list for download
                with st.chat_message("assistant"):
                    st.markdown("👋 See you again! Good luck with your learning.")
                
                # Stop the chat
                st.session_state.chat_active = False
                st.rerun() # Rerun to remove the input box immediately

            # --- NORMAL CHAT LOGIC ---
            else:
                # 1. Display User Message
                with st.chat_message("user"):
                    st.markdown(user_input)
                
                # 2. Add to History (So it gets downloaded)
                st.session_state.messages.append({"role": "user", "content": user_input})

                # 3. Generate & Display AI Response
                with st.chat_message("assistant"):
                    with st.spinner("Thinking..."):
                        response_text = get_llm_response(user_input, st.session_state.module, st.session_state.experience)
                        st.markdown(response_text)
                        
                        # 4. Add AI Response to History (So it gets downloaded)
                        st.session_state.messages.append({"role": "assistant", "content": response_text})
                
                # Force a rerun to update the sidebar download button with the new message immediately
                st.rerun()
    
    else:
        # If chat ended (User said bye)
        st.info("👋 Chat ended. You can download your history from the sidebar or start over.")