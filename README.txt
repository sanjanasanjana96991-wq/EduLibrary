EDULIBRARY WEBSITE - START HERE

1. Install Python 3.11 or newer from https://www.python.org/downloads/
   During installation on Windows, tick "Add Python to PATH".
2. Install Visual Studio Code from https://code.visualstudio.com/
3. Extract this ZIP file.
4. In VS Code choose File > Open Folder and select the extracted edulibrary_website folder.
5. Open Terminal > New Terminal.
6. Create a virtual environment:
      py -m venv venv
7. Activate it on Windows:
      .\venv\Scripts\activate
   If PowerShell blocks activation, use Command Prompt terminal and run:
      venv\Scripts\activate.bat
8. Install packages:
      python -m pip install -r requirements.txt
9. Run:
      python app.py
10. Open http://127.0.0.1:5000 in Chrome.

TEST THE WEBSITE
- Register one account with role Student.
- Register a second account with role Teacher.
- Login as Teacher, upload a PDF or video, and create a quiz.
- Logout, login as Student, open Resources and take the quiz.

IMPORTANT SECURITY / PUBLIC DEPLOYMENT
- This is a learning-project starter. Before public deployment, set a strong SECRET_KEY.
- Do not use Flask debug mode on a public server.
- The current version uses SQLite and stores uploaded files in static/uploads.
- For a public production deployment, use persistent storage and regular backups. A hosting provider's temporary filesystem can erase SQLite data and uploads after redeploy/restart.
- Do not let untrusted users self-register as Teachers on a real public school platform. Teacher accounts should be approved by an administrator.
- This starter includes the core pages and workflows, but password reset, email verification, admin approval, and production-grade cloud file storage are not included.

DESIGN UPDATE
The interface has been restyled to follow the supplied 9-screen EduLibrary reference:
Home, Login, Register, Student Dashboard, Digital Library, Quiz, Teacher Dashboard,
Upload Material and Quiz Result. The updated styling is responsive for laptop and mobile.
