
# AI-Based Police Complaint Portal

An AI-powered web application designed to simplify online police complaint registration, automatic complaint classification, and complaint tracking.

## About the Project

The AI-Based Police Complaint Portal provides a digital platform where citizens can register themselves, submit complaints online, and track their complaint status.

The system uses a Machine Learning model to analyse complaint descriptions and automatically predict their categories.

## Key Features

- Citizen Registration and Login
- Online Complaint Registration
- AI-Based Complaint Classification
- Automatic Complaint ID Generation
- Complaint Status Tracking
- Separate Police Login
- Branch-Wise Complaint Management
- Police Dashboard
- Complaint Status Updates

## Technologies Used

| Technology | Purpose |
|---|---|
| Python | Backend and AI model |
| Flask | Web application framework |
| HTML | Webpage structure |
| CSS | Website styling |
| JavaScript | Interactive features |
| Supabase | Database |
| Multinomial Naive Bayes | Complaint classification |
| JSON | AI model storage |

## AI Model

The project uses the Multinomial Naive Bayes algorithm to classify complaints into six categories:

1. Theft
2. Cybercrime
3. Harassment
4. Missing Person
5. Lost Property
6. Property Damage

The model analyses complaint text and predicts the most suitable category based on patterns learned from the training dataset.

## Project Structure

```text
AI-Based-Police-Complaint-Portal/
├── backend/
│   ├── app.py
│   └── train_complaint_model.py
├── frontend/
│   ├── css/
│   └── js/
├── models/
│   ├── complaint_category_model.json
│   └── complete_training_dataset.csv
├── templates/
├── .gitignore
└── README.md
```

## How to Run the Project

1. Clone the repository.
2. Create and activate a Python virtual environment.
3. Install the required dependencies.
4. Create a `.env` file with the required Supabase and Flask configuration.
5. Run the application.

```bash
python -m venv .venv
```

Install dependencies:

```bash
pip install flask supabase python-dotenv
```

Run:

```bash
python ./backend/app.py
```

Open your browser at:

```text
http://127.0.0.1:5000
```

## Future Scope

- Multilingual complaint classification
- Improved Machine Learning models
- Complaint analytics and reports
- Email and SMS notifications
- Integration with official police systems

## Project Purpose

This project is developed as an academic project to demonstrate the use of Artificial Intelligence, Machine Learning, and Web Development in digital complaint management.
