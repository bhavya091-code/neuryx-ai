import streamlit as st
from hybrid_search import hybrid_search
from answer_generator import generate_answer

st.set_page_config(page_title="Neuryx AI", layout="wide")
st.title("Neuryx AI — Evidence Investigation Assistant")

if "messages" not in st.session_state:
    st.session_state.messages = []
if "history" not in st.session_state:
    st.session_state.history = []

for msg in st.session_state.messages:
    with st.chat_message(msg["role"]):
        st.markdown(msg["content"])

if prompt := st.chat_input("Ask an investigative question..."):
    st.session_state.messages.append({"role": "user", "content": prompt})
    with st.chat_message("user"):
        st.markdown(prompt)

    with st.chat_message("assistant"):
        with st.spinner("Searching knowledge base & generating answer..."):
            results = hybrid_search(prompt)

            # Extract context string whether hybrid_search returns a tuple or dict
            if isinstance(results, dict):
                context_text = results.get("context_text", str(results))
            elif isinstance(results, tuple):
                # Find the string element (or join string elements) in the returned tuple
                str_items = [item for item in results if isinstance(item, str)]
                context_text = "\n\n".join(str_items) if str_items else str(results)
            else:
                context_text = str(results)

            try:
                answer = generate_answer(prompt, context_text, conversation_history=st.session_state.history)
            except TypeError:
                answer = generate_answer(prompt, context_text)

            st.markdown(answer)
            with st.expander("Retrieved Evidence"):
                st.text(context_text[:6000])

    st.session_state.messages.append({"role": "assistant", "content": answer})
    st.session_state.history.append({"question": prompt, "answer": answer})