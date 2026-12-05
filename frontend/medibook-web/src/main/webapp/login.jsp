<!DOCTYPE html>
<html>
<head>
    <meta charset="UTF-8">
    <title>Login - MediBook-T26</title>
    <link rel="stylesheet"
      href="${pageContext.request.contextPath}/css/style.css">
</head>
<body>
   <main class="auth-container">
        <section class="auth-card">

            <h1>MediBook-T26</h1>
    <h2>Patient Login</h2>

    <% if ("1".equals(request.getParameter("registered"))) { %>
        <p style="color: green;">Registration successful! You can now log in.</p>
    <% } %>

    <p style="color: red;">${error}</p>


<form action="${pageContext.request.contextPath}/login" method="post">

    <label>Email</label>
    <input type="email" name="email" placeholder="Enter your email" required>

    <label>Password</label>
    <input type="password" name="password" placeholder="Enter your password" required>

    <button type="submit">Log In</button>

</form>


    <p>
        Don't have an account?
        <a href="${pageContext.request.contextPath}/register.jsp">Register</a>
    </p>

        </section>
    </main>
    
</body>
</html>