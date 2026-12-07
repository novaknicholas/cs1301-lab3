# Lab 4: Agent page
# TODO: Rename this file to fit your page. Keep the number at the front.
#
# Your chatbot again, but now the agent can call your own Python functions as tools
# (see "Giving Your Agent Tools" on Canvas).
# It should:
#   - include at least 2 data-processing functions for your API, written by you, with type
#     hints and docstrings (the agent reads these to decide when to use each tool)
#   - include at least 2 extra tools, which you may build with help from AI. Base these tools
#     on the "cool things to do" in your Dream Project Plan (see "Building Tools for Your Plan" on Canvas)
#   - leave a comment on each tool, and any other code, that AI helped you write
#   - give your tools to a Pydantic AI Agent with tools=[...]
#   - use Streamlit's chat elements, remember the conversation, and use try/except
#   - show what the agent did: which tools it called, and a display of their results
#     (see "Displaying What the Agent Does" on Canvas)

import os
import csv
import streamlit as st
from pydantic_ai import Agent
from pydantic_ai.models.fallback import FallbackModel
from pydantic_ai.messages import ToolCallPart, ToolReturnPart

os.environ["GOOGLE_API_KEY"] = st.secrets["GOOGLE_API_KEY"]


# Your tools go here (You must define your tools before your agent!):
def get_iphone_specs(model_name: str) -> dict:
    """Return specifications for an Apple iPhone matching the given model name"""
    with open("Mobiles Dataset (2025).csv", "r", encoding="cp1252") as file:
        reader = csv.DictReader(file)
        for row in reader:
            if row["Company Name"] == "Apple" and "iPhone" in row["Model Name"] and model_name.lower() in row["Model Name"].lower():
                return row            
        return {}


def find_iphones_by_price(max_price: float) -> list:
    """Find Apple phones with a US launch price at or below max_price."""
    matching_phones = []
    with open("Mobiles Dataset (2025).csv", "r", encoding="cp1252") as file:
        reader = csv.DictReader(file)
        for row in reader:
            if row["Company Name"] == "Apple" and "iPhone" in row["Model Name"]:
                price_text = row["Launched Price (USA)"]

                price_text = price_text.replace("USD", "")
                price_text = price_text.replace("$", "")
                price_text = price_text.replace(",", "")

                if price_text.strip() != "":
                    price = float(price_text)

                    if price <= max_price:
                        matching_phones.append(row)

    return matching_phones

    
# AI-assisted extra tool: compares two Apple devices.
def compare_iphones(model1: str, model2: str) -> dict:
    """
    Compare the specifications of two iPhone models.
    """
    phone1 = get_iphone_specs(model1)
    phone2 = get_iphone_specs(model2)

    if not phone1 or not phone2:
        return {"error": "One or both iPhone models were not found."}

    return {
        "First iPhone": phone1,
        "Second iPhone": phone2
    }

# AI-assisted extra tool: recommends iPhones based on price and RAM.
def recommend_iphones(max_price: float, min_ram: float) -> list:
    """
    Recommend Apple iPhones matching a maximum US launch price
    and minimum RAM requirement in GB.
    """
    affordable_phones = find_iphones_by_price(max_price)
    recommendations = []

    for phone in affordable_phones:
        ram_text = phone["RAM"]
        try:
            ram = float(ram_text.upper().replace("GB", "").strip())
        except ValueError:
            continue

        if ram >= min_ram:
            recommendations.append(phone)

    return recommendations


iphone_agent = Agent(
    
    
    FallbackModel(
    "google:gemini-3.5-flash-lite",
    "google:gemini-3.1-flash-lite",
    "google:gemini-3.8-flash"),
    tools=[
        get_iphone_specs,
        find_iphones_by_price,
        compare_iphones,
        recommend_iphones
    ],
    instructions=(
        "You are an AI assistant that helps users explore iPhone specifications. "
        "Use the provided Python tools to look up information from our dataset. "
        "Help users compare iPhones and find models matching their preferences. "
        "All prices in the dataset represent original US launch prices, "
        "not current retail prices. "
        "Do not invent specifications that are not in the dataset."
    )
)

# Initialize separate conversation history for the Lab 4 agent
if "agent_memory" not in st.session_state:
    st.session_state.agent_memory = []

if "agent_messages" not in st.session_state:
    st.session_state.agent_messages = []

st.title("iPhone AI Agent")

for role, message in st.session_state.agent_messages:
    with st.chat_message(role):
        st.write(message)

prompt = st.chat_input("Ask about iPhone specifications...")

if prompt:
    with st.chat_message("user"):
        st.write(prompt)

    st.session_state.agent_messages.append(("user", prompt))

    try:
        with st.spinner("Thinking..."):
            result = iphone_agent.run_sync(
                prompt,
                message_history=st.session_state.agent_memory
            )

        st.session_state.agent_memory = result.all_messages()

# Bonus: use tabs to display ai response and steps
        with st.chat_message("assistant"):
            tab1, tab2 = st.tabs(["AI Response", "Agent Steps"])

            with tab1:
                st.write(result.output)

            with tab2:
                for message in result.new_messages():
                    for part in message.parts:
                        if isinstance(part, ToolCallPart):
                            st.write("Tool called:", part.tool_name)
                            st.write("Arguments:", part.args)
                        elif isinstance(part, ToolReturnPart):
                            st.write("Tool result:", part.content)

        st.session_state.agent_messages.append(
            ("assistant", result.output)
        )

    except Exception:
        st.error("Sorry, something went wrong. Please try again.")

