import json
import os
from dotenv import load_dotenv
from openai import OpenAI
# import anthropic
# import google.generativeai
import gradio as gr
import base64
from io import BytesIO
from PIL import Image


# Load environment variables in a file called .env
load_dotenv(override=True)

openai_api_key = os.getenv('OPENAI_API_KEY')
# anthropic_api_key = os.getenv('ANTHROPIC_API_KEY')
# google_api_key = os.getenv('GOOGLE_API_KEY')


# Connect to OpenAI, Anthropic and Google
openai = OpenAI()
# claude = anthropic.Anthropic()
# google.generativeai.configure()


# A generic system message
system_message = "You are a helpful assistant for an Airline called AI Airlines. "
system_message += "Give short, courteous answers, no more than 1 sentence. "
system_message += "Always be accurate. If you don't know the answer, say so."

# Default model
MODEL = "gpt-4o-mini"

ticket_prices = {"london": "$799", "paris": "$899", "tokyo": "$1400", "berlin": "$499", "spokane": "$299"}

price_function = {
    "name": "get_ticket_price",
    "description": "Get the price of a return ticket to the destination city. Call this whenever you need to know the ticket price, for example when a customer asks 'How much is a ticket to this city'",
    "parameters": {
        "type": "object",
        "properties": {
            "destination_city": {
                "type": "string",
                "description": "The city that the customer wants to travel to",
            },
        },
        "required": ["destination_city"],
        "additionalProperties": False
    }
}

tools = [{"type": "function", "function": price_function}]


def main() -> None:
    ### High level entry point ###
    with gr.Blocks() as ui:
        
        with gr.Row():
            gr.Markdown("# AI Airlines - Your Travel Assistant") 
        with gr.Row():
            chatbot = gr.Chatbot(height=500, type="messages")
            image_output = gr.Image(height=500)
        with gr.Row():
            entry = gr.Textbox(label="Chat with our AI Assistant:")
        with gr.Row():
            clear = gr.Button("Clear")

        def do_entry(message, history):
            history += [{"role": "user", "content": message}]
            return "", history

        entry.submit(do_entry, inputs=[entry, chatbot], outputs=[entry, chatbot]).then(
            chat, inputs=chatbot, outputs=[chatbot, image_output]
        )
        clear.click(lambda: None, inputs=None, outputs=chatbot, queue=False)

    ui.launch(inbrowser=True)


def chat(history):
    messages = [{"role": "system", "content": system_message}] + history
    response = openai.chat.completions.create(
        model=MODEL, messages=messages, tools=tools)
    image = None

    if response.choices[0].finish_reason == "tool_calls":
        message = response.choices[0].message
        response, city = handle_tool_call(message)
        messages.append(message)
        messages.append(response)
        image = artist(city)
        response = openai.chat.completions.create(
            model=MODEL, messages=messages)

    reply = response.choices[0].message.content
    history += [{"role": "assistant", "content": reply}]

    # Comment out or delete the next line if you'd rather skip Audio for now..
    # talker(reply)

    return history, image


def artist(city):
    image_response = openai.images.generate(
        model="dall-e-3",
        prompt=f"An image representing a vacation in {city}, showing tourist spots and everything unique about {city}, in a vibrant pop-art style",
        size="1024x1024",
        n=1,
        response_format="b64_json",
    )
    image_base64 = image_response.data[0].b64_json
    image_data = base64.b64decode(image_base64)
    return Image.open(BytesIO(image_data))


def get_ticket_price(destination_city):
    # Example tool function to get ticket prices
    city = destination_city.lower()
    return ticket_prices.get(city, "Unknown")


def handle_tool_call(message):
    tool_call = message.tool_calls[0]
    arguments = json.loads(tool_call.function.arguments)
    city = arguments.get('destination_city')
    price = get_ticket_price(city)
    response = {
        "role": "tool",
        "content": json.dumps({"destination_city": city, "price": price}),
        "tool_call_id": tool_call.id
    }
    return response, city


# def select_model(company_name: str, url: str, model: str):
#     yield ""
#     prompt = f"Please generate a company brochure for {company_name}. Here is their landing page:\n"
#     prompt += Website(url).get_contents()
#     if model == "gpt-4o-mini":
#         result = call_gpt(prompt, model)
#     elif model == "claude-3-5-haiku-latest":
#         result = call_claude(prompt, model)
#     elif model == "gemini-1.5-flash":
#         result = call_gemini(prompt, model)
#     elif model == "gemini-2.5-flash-lite":
#         result = call_gemini(prompt, model)
#     else:
#         raise ValueError("Unknown model")
#     yield from result


# def call_gpt(prompt: str, model: str):
#     # Prepare messages for OpenAI
#     messages = [
#         {"role": "system", "content": system_message},
#         {"role": "user", "content": prompt}
#     ]

#     # Call the OpenAI API with streaming
#     stream = openai.chat.completions.create(
#         model=model,
#         messages=messages,
#         stream=True
#     )

#     # Stream the response back to the user
#     response = ""
#     for chunk in stream:
#         response += chunk.choices[0].delta.content or ""
#         yield response


# def call_claude(prompt: str, model: str):
#     # Prepare messages for Claude
#     messages = [{"role": "user", "content": prompt}]

#     # Call the Claude API with streaming
#     result = claude.messages.stream(
#         model=model,
#         system=system_message,
#         messages=messages,
#         temperature=0.7,
#         max_tokens=1000
#     )

#     # Stream the response back to the user
#     response = ""
#     with result as stream:
#         for text in stream.text_stream:
#             response += text or ""
#             yield response


# def call_gemini(prompt: str, model: str):
#     # Call the Gemini API with streaming
#     gemini = google.generativeai.GenerativeModel(
#         model_name=model,
#         system_instruction=system_message
#     )

#     # Stream the response back to the user
#     result = ""
#     for response in gemini.generate_content(prompt, stream=True):
#         result += response.text or ""
#         yield result


if __name__ == "__main__":
    main()
