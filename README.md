# 🛍️ SmartShop - AI-Powered E-Commerce Platform

![Python](https://img.shields.io/badge/Python-3.14-blue?logo=python&logoColor=white)
![Django](https://img.shields.io/badge/Django-6.0-green?logo=django&logoColor=white)
![MySQL](https://img.shields.io/badge/MySQL-8.0-orange?logo=mysql&logoColor=white)
![Google Gemini](https://img.shields.io/badge/Google%20Gemini-AI-4285F4?logo=google&logoColor=white)
![Tests](https://img.shields.io/badge/Tests-32%20Passing-success)
![License](https://img.shields.io/badge/License-MIT-blue.svg)

An intelligent e-commerce platform leveraging **Google Gemini AI** to provide personalized shopping experiences through advanced recommendation systems, natural language search, and conversational assistance.

## 🎯 Project Overview

**Academic Project for:** SCTP Professional Diploma in Full Stack Web Development  
**Module:** Generative AI (Bundled) (SF)  
**Student:** Andrew Loh Yee Boon  
**Institution:** Lithan EduCLaaS  
**Grade:** A- (88/100) - Pass with Distinction ⭐

## ✨ Key Features

### 🤖 AI-Powered Features (Google Gemini API)

1. **Personalized Product Recommendations** - AI-driven suggestions based on user behavior
2. **Smart Search with NLP** - Natural language understanding for product searches
3. **Virtual Shopping Assistant** - AI chatbot for customer support
4. **Dynamic Product Descriptions** - AI-generated engaging product content
5. **Customer Review Summarization** - Automated sentiment analysis and insights

### 🛠️ Core Features

- User authentication & authorization
- Product catalog with categories
- Purchase history tracking
- RESTful API with Django REST Framework
- Responsive Bootstrap 5 UI
- Docker containerization
- Comprehensive test suite (32 tests)
- Graceful AI fallback mechanisms

## 📦 Tech Stack

| Component | Technology | Version |
|-----------|------------|---------|
| Backend | Django | 6.0 |
| Language | Python | 3.14 |
| Database | MySQL | 8.0 |
| AI Engine | Google Gemini API | Latest |
| API Framework | Django REST Framework | 3.16 |
| Frontend | Bootstrap | 5.3 |
| Containerization | Docker | Latest |

## 🚀 Quick Start

### Prerequisites

- Python 3.11+
- MySQL 8.0
- Google Gemini API key

### Installation

1. **Clone the repository**
```bash
git clone https://github.com/andrewlohyeeboon/SmartShop-AI-ECommerce.git
cd SmartShop-AI-ECommerce
```

2. **Set up virtual environment**
```bash
python -m venv .venv
source .venv/bin/activate  # On Windows: .venv\Scripts\activate
```

3. **Install dependencies**
```bash
cd backend
pip install -r requirements.txt
```

4. **Configure environment**
```bash
cp .env.example .env
# Edit .env and add your GEMINI_API_KEY
```

5. **Set up database**
```bash
python manage.py migrate
python manage.py seed_data
```

6. **Run server**
```bash
python manage.py runserver
```

Visit: http://127.0.0.1:8000

## 👥 Demo Accounts

| Username | Password | Profile |
|----------|----------|---------|
| john_tech | password123 | Electronics enthusiast |
| admin | admin123 | Superuser (admin panel) |

## 🧪 Testing
```bash
python manage.py test smartshop -v 2
```

**Results:** 32/32 tests passing ✅

## 🐳 Docker Deployment
```bash
docker-compose up --build
```

## 🔐 Security Features

- CSRF protection
- SQL injection prevention (Django ORM)
- XSS prevention (template auto-escaping)
- Secure password hashing (PBKDF2)
- Environment variable management
- Session security

## 🎓 Academic Context

**Program:** SCTP Professional Diploma in Full Stack Web Development  
**Grade:** A- (88/100) - Pass with Distinction  
**Instructor Feedback:** *"Impressive work... production-quality"*

## 📄 License

MIT License - see LICENSE file for details

## 👤 Author

**Andrew Loh Yee Boon**  
Email: myutilitymail23@gmail.com  
Program: SCTP Professional Diploma in Full Stack Web Development

## 🙏 Acknowledgments

- Instructor: Ei Thandar Khaing
- Institution: Lithan EduCLaaS
- Google Gemini API for AI capabilities

---

⭐ **Star this repo if you find it helpful!**

*Built with ❤️ for learning and innovation*
