# AI Flashcard Generator

A modern, full-stack web application that uses AI to convert study notes into interactive flashcards. Designed for students to maximize learning efficiency.

## Features

- **AI-Powered Generation:** Automatically extracts key concepts from notes.
- **Interactive Study Mode:** Flip cards, track progress, shuffle, and review mastered/need-practice cards.
- **Deck Management:** Save, organize, view, and delete custom decks.
- **User Authentication:** Secure registration and login.
- **Progress Tracking:** View learning statistics on your profile.

## Technology Stack

- **Backend:** Python, Flask, SQLAlchemy ORM, Flask-Login, Flask-Bcrypt
- **Frontend:** HTML5, CSS3, JavaScript, Bootstrap 5
- **Database:** SQLite
- **AI Integration:** OpenAI API (`gpt-4o-mini`)

## Setup Instructions (Windows)

1. **Open PowerShell and navigate to your desired directory.**

2. **Clone or navigate to the project directory:**
   ```powershell
   cd ai_flashcard_generator
   ```

3. **Create a virtual environment:**
   ```powershell
   python -m venv venv
   ```

4. **Activate the virtual environment:**
   ```powershell
   .\venv\Scripts\Activate
   ```

5. **Install dependencies:**
   ```powershell
   pip install -r requirements.txt
   ```

6. **Environment Variables Configuration:**
   Copy the `.env.example` file to create a `.env` file:
   ```powershell
   Copy-Item .env.example .env
   ```
   Open the `.env` file and add a real random string for `FLASK_SECRET_KEY` and your actual OpenAI API Key for `OPENAI_API_KEY`.

7. **Run the Application:**
   ```powershell
   python app.py
   ```
   The database tables will be created automatically on the first run inside the `instance` folder.

8. **Access the App:**
   Open your browser and navigate to `http://127.0.0.1:5000`

## Obtaining an OpenAI API Key
1. Go to [platform.openai.com](https://platform.openai.com/).
2. Sign up or log in.
3. Navigate to the API keys page.
4. Click "Create new secret key".
5. Copy the key and paste it into your `.env` file. (Note: Using the API may require adding billing details to your OpenAI account).

## Troubleshooting

- **Error: "OpenAI API Key is not configured":** Ensure your `.env` file has a valid `OPENAI_API_KEY`.
- **Database Errors:** If the database becomes corrupted, delete the `instance/flashcards.db` file and restart the application to recreate it.
- **ModuleNotFoundError:** Ensure your virtual environment is activated and you have run `pip install -r requirements.txt`.
