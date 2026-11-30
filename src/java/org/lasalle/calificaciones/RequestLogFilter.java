package org.lasalle.calificaciones;

import jakarta.servlet.Filter;
import jakarta.servlet.FilterChain;
import jakarta.servlet.ServletException;
import jakarta.servlet.ServletRequest;
import jakarta.servlet.ServletResponse;
import jakarta.servlet.http.HttpServletRequest;
import jakarta.servlet.http.HttpServletResponse;
import java.io.IOException;
import java.time.Instant;
import java.util.LinkedHashMap;
import java.util.UUID;

/** One JSON line per API request, collected from stdout by Northflank. */
public final class RequestLogFilter implements Filter {
    @Override
    public void doFilter(ServletRequest request, ServletResponse response, FilterChain chain)
            throws IOException, ServletException {
        HttpServletRequest req = (HttpServletRequest) request;
        HttpServletResponse res = (HttpServletResponse) response;
        String requestId = UUID.randomUUID().toString();
        res.setHeader("X-Request-ID", requestId);
        long start = System.nanoTime();
        boolean completed = false;
        try {
            chain.doFilter(request, response);
            completed = true;
        } finally {
            var entry = new LinkedHashMap<String, Object>();
            entry.put("timestamp", Instant.now().toString());
            entry.put("event", "http_request");
            entry.put("method", req.getMethod());
            // URI excludes query parameters. Never log bodies, cookies or Authorization.
            String path = req.getRequestURI();
            entry.put("path", path.substring(0, Math.min(path.length(), 1024)));
            entry.put("status", completed ? res.getStatus() : 500);
            entry.put("durationMs", (System.nanoTime() - start) / 1_000_000);
            entry.put("requestId", requestId);
            // Gson escapes control characters so input cannot create extra log lines.
            System.out.println(Json.GSON.toJson(entry));
        }
    }
}
