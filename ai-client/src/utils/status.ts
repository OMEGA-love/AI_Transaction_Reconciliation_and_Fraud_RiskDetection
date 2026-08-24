import type { MatchStatus, ReviewStatus } from "../types/reconciliation";


export function getStatusColor(status: MatchStatus) {
    switch (status) {
        case "MATCHED":
            return "green";
        case "SUGGESTED":
            return "orange";
        case "UNMATCHED":
            return "red";
    }
}


export function getReviewStatusColor(status: ReviewStatus) {
    switch (status) {
        case "CONFIRMED":
            return "green";
        case "REJECTED":
            return "red";
        case "PENDING":
            return "blue";
    }
}


export function getRiskColor(level: string) {
    switch (level) {
        case "HIGH":
            return "red";
        case "MEDIUM":
            return "orange";
        default:
            return "green";
    }
}
