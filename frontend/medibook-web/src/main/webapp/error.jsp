<%@ page import="com.medibook.servlet.ServletSupport" %>
<%@ page import="com.medibook.view.View" %>
<%@ page contentType="text/html; charset=UTF-8" %>
<% String error = (String) request.getAttribute("error.message"); if (error == null || error.isBlank()) error = ServletSupport.connectionError(); %>
<!DOCTYPE html><html><head><meta charset="UTF-8"><title>Something went wrong - <%= View.clinicName() %></title><link rel="stylesheet" href="${pageContext.request.contextPath}/css/style.css"></head>
<body><header class="navbar"><div class="brand"><span class="brand-mark"><svg class="icon" viewBox="0 0 24 24"><path d="M12 5v14M5 12h14"/></svg></span> <%= View.clinicName() %></div></header>
<main class="container"><section class="summary-card error-card"><div class="error-mark"><svg class="icon" viewBox="0 0 24 24"><path d="M10.3 3.7 2.5 17a2 2 0 0 0 1.7 3h15.6a2 2 0 0 0 1.7-3L13.7 3.7a2 2 0 0 0-3.4 0Z"/><path d="M12 9v4M12 17h.01"/></svg></div><h1>We couldn’t complete that request</h1><p class="alert alert-error"><%= View.html(error) %></p><a class="btn btn-primary" href="${pageContext.request.contextPath}/doctors">Back to doctors</a><a class="back-link" href="${pageContext.request.contextPath}/login.jsp">Go to login</a></section></main></body></html>
