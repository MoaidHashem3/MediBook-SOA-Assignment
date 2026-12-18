package com.medibook.servlet;
import com.medibook.config.AppConfig;

import jakarta.servlet.Filter;
import jakarta.servlet.FilterChain;
import jakarta.servlet.ServletException;
import jakarta.servlet.annotation.WebFilter;
import jakarta.servlet.http.HttpServletRequest;
import jakarta.servlet.http.HttpServletResponse;
import jakarta.servlet.http.HttpSession;

import java.io.IOException;
@WebFilter(urlPatterns = {
    "/index.jsp",
    "/slots.jsp",
    "/doctors",
    "/slots",
    "/quote",
    "/book",
    "/book.jsp",
    "/confirmation.jsp",
    "/my-appointments",
    "/my-appointments.jsp",
    "/cancel",
    "/doctor-dashboard",
    "/doctor.jsp",
    "/complete"
})
public class AuthFilter implements Filter {

    @Override
    public void doFilter(jakarta.servlet.ServletRequest request,
                         jakarta.servlet.ServletResponse response,
                         FilterChain chain)
            throws IOException, ServletException {

        HttpServletRequest httpRequest = (HttpServletRequest) request;
        HttpServletResponse httpResponse = (HttpServletResponse) response;

        HttpSession session = httpRequest.getSession(false);
if ("true".equalsIgnoreCase(AppConfig.get("demo.mode"))) {
    chain.doFilter(request, response);
    return;
}
        if (session == null || session.getAttribute("patientId") == null) {
            httpResponse.sendRedirect(
                httpRequest.getContextPath() + "/login.jsp"
            );
            return;
        }

        chain.doFilter(request, response);
    }
}
