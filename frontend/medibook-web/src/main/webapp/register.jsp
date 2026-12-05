<!DOCTYPE html>
<html>
<head>
    <meta charset="UTF-8">
    <title>Register - MediBook-T26</title>
    <link rel="stylesheet"
      href="${pageContext.request.contextPath}/css/style.css">
</head>
<body>
<body>

    <main class="auth-container">
        <section class="auth-card">

            <h1>MediBook-T26</h1>
    <h2>Create your patient account</h2>

    <p style="color: red;">${error}</p>

    <form action="${pageContext.request.contextPath}/register" method="post">

        <label>Full Name</label>
        <input type="text" name="name" required>

        <label>Email</label>
        <input type="email" name="email" required>

        <label>Phone</label>
        <input type="tel" name="phone" required>

        <label>Password</label><br>
        <input type="password" name="password" required>

        <label>Insurance Plan Code (optional)</label>
        <input type="text" name="insurance_plan_code">

        <button type="submit">Register</button>

    </form>

    <p>
        Already have an account?
        <a href="${pageContext.request.contextPath}/login.jsp">Log in</a>
    </p>


        </section>
    </main>

</body>
   
</body>
</html>