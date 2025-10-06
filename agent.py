from browser_use import Agent, ChatGoogle
from dotenv import load_dotenv
import asyncio
import os

load_dotenv()

def create_todo_task():
    """Create a task based on the Squad Health Assignment instructions"""
    task = """
    You are an AI agent tasked with completing the Squad Health Assignment. Based on these instructions, you need to:

    Step 1:
    - Navigate to https://staging.squadhealth.ai/interview
    - Handle any randomly generated iFrames and Cloudflare bot challenges
    - Once you get a verification successful message and the browser page content has now changed
    - Look for a Print PDF button on the screen, this PDF buttons may have couple of iframes overlayed find a way to navigate through them and click on Print PDF button

    Step 2: Extract content from PDF
    - There might be a lot of iframes and nested iframes on the page, look for an iframe which has a button that says Print PDF
    - Once you find the button click on the Print button.
    - Wait for me to perform an action and switch to the PDF viewer tab.
    - Read through all the text from the PDF and store the content in memory for future use.
    - Once you have all the text content stored, close the PDF Viewing tab and switch back.

    Step 3: Analyze Text Using LLM
    - Using the extracted text stored in memory as context check for the question on the screen/in the form section of the interview page
    - As you fill up one input box another question arises, Fill out the text box with the answer for that question. Make sure you answer all the questions that popup
    - Ensure that you're not missing the context of the exercise, neither are you missing any bit from the details extracted from the PDF
    - Click on the Submit button after filling out the form

    Important Notes:
    - Handle Cloudflare challenges and iFrames properly
    - Extract text accurately from the PDF
    - Use proper context to answer the question
    - Ensure the bot clicks Submit at the end
    """
    return task

async def main():
    
    # Create task based on the instructions
    full_task = create_todo_task()
    
    # Initialize the agent
    llm = ChatGoogle(model="gemini-2.5-flash")
    agent = Agent(task=full_task, llm=llm)
    
    print("Starting Squad Health Assignment automation...")
    print("Instructions loaded from todo.md")
    
    # Run the agent
    await agent.run()

if __name__ == "__main__":
    asyncio.run(main())