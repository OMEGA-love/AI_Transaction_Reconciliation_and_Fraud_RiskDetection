import axios from "axios";


const configuredBaseUrl = import.meta.env.VITE_API_BASE_URL?.trim();

const api = axios.create({
    baseURL: configuredBaseUrl || "/api",
    timeout: 30000,
});


api.interceptors.response.use(
    response => response,
    error => Promise.reject(error),
);


export function getApiErrorMessage(error: unknown, fallback: string): string {
    if (!axios.isAxiosError(error)) {
        return fallback;
    }

    const detail = error.response?.data?.detail;
    if (typeof detail === "string" && detail.trim()) {
        return detail;
    }
    if (Array.isArray(detail) && detail.length > 0) {
        const firstError = detail[0];
        if (typeof firstError?.msg === "string") {
            const location = Array.isArray(firstError.loc)
                ? firstError.loc.filter((part: unknown) => part !== "body").join(".")
                : "";
            return location ? `${location}: ${firstError.msg}` : firstError.msg;
        }
    }
    if (detail && typeof detail === "object") {
        if (typeof detail.message === "string" && detail.message.trim()) {
            const firstError = Array.isArray(detail.errors) ? detail.errors[0] : undefined;
            return firstError?.message
                ? `${detail.message}: ${firstError.message}`
                : detail.message;
        }
    }
    if (typeof error.response?.data?.message === "string") {
        return error.response.data.message;
    }
    return fallback;
}


export default api;
