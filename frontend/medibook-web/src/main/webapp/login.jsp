<%@ page import="com.medibook.view.View" %>
<!DOCTYPE html>
<html>
<head>
    <meta charset="UTF-8">
    <title>Login - <%= View.clinicName() %></title>
    <link rel="stylesheet"
      href="${pageContext.request.contextPath}/css/style.css">
</head>
<body>
   <main class="auth-container">
        <section class="auth-card">

            <div class="auth-brand"><span class="brand-mark" aria-hidden="true"><svg class="icon" viewBox="0 0 24 24"><path d="M12 5v14M5 12h14"/></svg></span></div>
            <h1><%= View.clinicName() %></h1>
    <h2><svg class="icon" viewBox="0 0 24 24" aria-hidden="true"><path d="M20 21a8 8 0 0 0-16 0"/><circle cx="12" cy="7" r="4"/></svg> Patient Login</h2>

    <% if ("1".equals(request.getParameter("registered"))) { %>
        <p class="inline-message alert-success">Registration successful! You can now log in.</p>
    <% } %>

    <p class="inline-message alert-error"><%= View.html(request.getAttribute("error")) %></p>


<form action="${pageContext.request.contextPath}/login" method="post">

    <label for="email"><svg class="icon" viewBox="0 0 24 24" aria-hidden="true"><rect x="3" y="5" width="18" height="14" rx="2"/><path d="m3 7 9 6 9-6"/></svg> Email</label>
    <input type="email" name="email" placeholder="Enter your email" required>

    <label for="password"><svg class="icon" viewBox="0 0 24 24" aria-hidden="true"><rect x="5" y="10" width="14" height="10" rx="2"/><path d="M8 10V7a4 4 0 0 1 8 0v3"/></svg> Password</label>
    <input type="password" name="password" placeholder="Enter your password" required>

    <button class="btn btn-primary" type="submit"><svg class="icon" viewBox="0 0 24 24" aria-hidden="true"><path d="M10 17l5-5-5-5M15 12H3M21 3v18"/></svg> Log In</button>

</form>


    <p>
        Don't have an account?
        <a href="${pageContext.request.contextPath}/register.jsp">Register</a>
    </p>

        </section>
    </main>
    
</body>
</html>
