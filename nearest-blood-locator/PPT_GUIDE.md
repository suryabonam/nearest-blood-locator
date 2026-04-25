# Nearest Blood Locator - Presentation Documentation & Reference Guide

This document captures every major detail of the "Nearest Blood Locator" project and categorizes it logically. Use this to construct your PPT slides, understand the tech stack for Viva, and explain the architecture to your audience.

---

## 📌 Slide 1: Title Slide
- **Title:** Nearest Blood Locator
- **Subtitle:** Bridging the Gap Between Blood Donors, Recipients, and Blood Banks
- **Presented By:** [Your Name / Team]

---

## 📌 Slide 2: Problem Statement & Objective
- **The Problem:** In medical emergencies, locating the exact blood group rapidly is often difficult. Traditional methods rely on phone calls or local network limits, causing critical delays.
- **The Solution:** A unified web platform connecting all stakeholders (Donors, Recipients, Blood Banks) in real-time, backed by location services.
- **Objective:** To eliminate communication lags, manage blood inventories efficiently, and visually map nearby blood sources.

---

## 📌 Slide 3: Technology Stack
**Frontend (Client-Side)**
- **Framework:** React.js (built with Vite for fast performance)
- **Routing:** React Router v7
- **Mapping & Geolocation:** Leaflet & React-Leaflet (`react-leaflet`, `leaflet`)
- **Styling:** Custom Vanilla CSS (kept simple and modular)

**Backend (Server-Side)**
- **Framework:** Python Flask (Microframework)
- **Database:** MySQL
- **ORM (Object Relational Mapping):** Flask-SQLAlchemy (manages SQL via Python classes)
- **Security & Auth:** Flask-JWT-Extended (JSON Web Tokens), Flask-Bcrypt (Password Hashing), Flask-CORS

---

## 📌 Slide 4: System Architecture (MVC Pattern)
The project strictly follows the **Model-View-Controller (MVC)** architectural pattern to keep code clean and scalable.
- **Models (Database):** Python classes in `models.py` that dictate the MySQL tables (`User`, `Donor`, `BloodBank`, etc.).
- **Views (Frontend):** React components inside `frontend/src/` handling what the user actually sees.
- **Controllers (Routes/API):** Flask Blueprints (`routes/donor_routes.py`, `blood_bank_routes.py`) containing the business logic.

---

## 📌 Slide 5: Database Schema & Core Entities
The backend database (`blood_locator`) comprises 5 interrelated tables:
1. **User Table:** The central authentication hub. Stores `username`, `email`, hashed passwords, and `role` (`donor`, `recipient`, `bank`).
2. **Donor Table:** Linked 1-to-1 with a User. Stores `blood_group`, textual `city`, `latitude`, `longitude`, and `availability_status`.
3. **Recipient Table:** Linked 1-to-1 with a User. Stores `required_blood_group`, `urgency_level` (Low, Medium, High, Critical), coordinates, and `city`.
4. **BloodBank Table:** Stores `name`, `address`, `contact_number`, `operating_hours`, and spatial coordinates (lat/lon).
5. **BloodStock Table:** Links to BloodBank. Tracks `blood_group`, `quantity`, and unit metrics. Features a composite unique constraint per bank & blood group.

---

## 📌 Slide 6: Key Features & Functionality
1. **Role-Based Workflows:** Distinct, customized dashboards based on whether the logged-in user is a Donor, Recipient, or Blood Bank admin.
2. **Geospatial Mapping (Leaflet):** Visual integration using React-Leaflet to plot donors and blood banks on an interactive OpenStreetMap.
3. **Advanced Search & Filter:** Ability for a recipient to filter available donors/banks by City and exact Blood Group.
4. **Location Intelligence:** Backend records Lat/Lon via geolocation to optionally enable Haversine distance calculations.
5. **Secure Authentication:** JWT token-based login ensures that API endpoints are protected and only accessible by verified roles.

---

## 📌 Slide 7: Backend API Structure Highlights
The application is structured into domain-driven Blueprints:
- **Auth Features (`app.py`):** 
  - `POST /api/register` (Handles logic for all 3 user roles simultaneously)
  - `POST /api/login` (Validates bcrypt hash, issues JWT)
- **Donor Features (`routes/donor_routes.py`):** 
  - Fetch all donors, toggle availability, search by location/blood group.
- **Recipient Features (`routes/recipient_routes.py`):** 
  - Post urgent blood requests, view status.
- **Blood Bank & Stock Features (`routes/blood_bank_routes.py`, `blood_stock_routes.py`):** 
  - Manage real-time inventory levels, prevent sub-zero stock updates.

---

## 📌 Slide 8: Code Quality & Best Practices (For Viva)
Be ready to highlight how professionally the code is structured:
- **Modularity:** Rather than creating a giant `app.py`, logic is abstracted into `routes/` and `models.py` using Flask Blueprints.
- **Security:** "Passwords are never stored in plaintext." `generate_password_hash` ensures data safety.
- **Error Handling:** Centralized custom error handlers (`@app.errorhandler(400)`, `404`, `500`) return clean JSON instead of crashing the server.
- **Asymmetric Data Storage:** The Frontend uses `localStorage` for JWT tokens while making authenticated fetch requests via Axios/Fetch API interceptors.

---

## 📌 Slide 9: Future Enhancements (Project Roadmap)
- **Live Notifications System:** Incorporate WebSockets / Socket.io for instantaneous critical alerts directly to donors' phones/browsers.
- **SMS/Email Triggers:** Integrate Twilio or SendGrid APIs to notify local donors when a highly critical request is placed.
- **Verification Portal:** Implement an Admin panel to manually verify hospitals and blood banks to prevent fraudulent data.
- **Mobile Expansion:** Rebuild the frontend using React Native for native iOS and Android experiences.

---

## 📌 Slide 10: Conclusion & Q&A
- **Summary:** The "Nearest Blood Locator" effectively transforms a stressful, chaotic process into a streamlined digital workflow using modern web technologies.
- **Opens Floor for Questions...**

---
### 💡 Extra Tips for Viva Preparation:
- **Why React over basic JS?** Explain that React's component-based virtual DOM allows for a highly reactive and faster UI, reusing components like forms and maps efficiently.
- **Why Flask over Django/Node?** Flask is lightweight, highly customizable, and perfectly suited for microservice-style APIs. Python makes geographical/data calculations easy.
- **How does the Map work?** Mention that Leaflet uses OpenStreetMap tiles; the Frontend queries the API, receives a JSON list of donors with `latitude` & `longitude`, and loops through them to render Marker components on the map canvas.
