<%@ page import="com.medibook.view.View" %>
<!DOCTYPE html>
<html>
<head>
    <meta charset="UTF-8">
    <title>Register - <%= View.clinicName() %></title>
    <link rel="stylesheet"
      href="${pageContext.request.contextPath}/css/style.css">
</head>
<body>
<body>

    <main class="auth-container">
        <section class="auth-card">

            <div class="auth-brand"><span class="brand-mark" aria-hidden="true"><svg class="icon" viewBox="0 0 24 24"><path d="M12 5v14M5 12h14"/></svg></span></div>
            <h1><%= View.clinicName() %></h1>
    <h2><svg class="icon" viewBox="0 0 24 24" aria-hidden="true"><path d="M20 21a8 8 0 0 0-16 0"/><circle cx="12" cy="7" r="4"/></svg> Create your patient account</h2>

    <p class="inline-message alert-error"><%= View.html(request.getAttribute("error")) %></p>

    <form action="${pageContext.request.contextPath}/register" method="post">

        <label for="name"><svg class="icon" viewBox="0 0 24 24" aria-hidden="true"><path d="M20 21a8 8 0 0 0-16 0"/><circle cx="12" cy="7" r="4"/></svg> Full Name</label>
        <input type="text" name="name" required>

        <label for="email"><svg class="icon" viewBox="0 0 24 24" aria-hidden="true"><rect x="3" y="5" width="18" height="14" rx="2"/><path d="m3 7 9 6 9-6"/></svg> Email</label>
        <input type="email" name="email" required>

        <label for="phone"><svg class="icon" viewBox="0 0 24 24" aria-hidden="true"><path d="M6 3h3l2 5-2 2a13 13 0 0 0 5 5l2-2 5 2v3a2 2 0 0 1-2 2C10 20 4 14 4 5a2 2 0 0 1 2-2Z"/></svg> Phone</label>
        <input type="tel" name="phone" required>

        <label for="password"><svg class="icon" viewBox="0 0 24 24" aria-hidden="true"><rect x="5" y="10" width="14" height="10" rx="2"/><path d="M8 10V7a4 4 0 0 1 8 0v3"/></svg> Password</label>
        <input type="password" name="password" required>

    <label for="insurance_plan_code"><svg class="icon" viewBox="0 0 24 24" aria-hidden="true"><path d="M12 3 4 6v5c0 5 3.5 8.5 8 10 4.5-1.5 8-5 8-10V6l-8-3Z"/><path d="m9 12 2 2 4-4"/></svg> Insurance Plan Code (optional)</label>
        <input type="text" name="insurance_plan_code">

        <button class="btn btn-primary" type="submit"><svg class="icon" viewBox="0 0 24 24" aria-hidden="true"><path d="M12 5v14M5 12h14"/></svg> Register</button>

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
