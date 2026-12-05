# MediBook – Clinic Appointment System

MediBook is a clinic appointment and billing system developed as part of the Service-Oriented Architecture course.

The system allows patients to register, browse doctors, view available appointment slots, book appointments, and manage their bookings. It also handles billing, insurance coverage, loyalty discounts, and appointment notifications.

The project is built using a Java JSP web application and five Python Flask microservices that communicate through REST APIs.

## How to Run the Frontend

1. Make sure Java, Maven, and Apache Tomcat 10 are installed.
2. Open a terminal in the frontend project directory.
3. Build the project using Maven:

   ```bash
   mvn clean package
   ```

4. Copy the generated `medibook.war` file from the `target` folder into Tomcat's `webapps` folder.
5. Start the Tomcat server.
6. Open the application in your browser:

   `http://localhost:8080/medibook/`


