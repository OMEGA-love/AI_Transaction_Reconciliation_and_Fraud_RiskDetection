export type MatchStatus = "MATCHED" | "SUGGESTED" | "UNMATCHED";
export type ReviewStatus = "PENDING" | "CONFIRMED" | "REJECTED";
export type PredictionSource = "ML_MODEL" | "RULE_FALLBACK";


export interface ReconciliationListItem {
    id: string;
    transactionId: string;
    invoiceId: string | null;
    invoiceNumber: string | null;
    transactionAmount: number;
    invoiceAmount: number | null;
    score: number;
    status: MatchStatus;
    reviewStatus: ReviewStatus;
    explanation: string | null;
    probability: number | null;
    predictionSource: PredictionSource | null;
    modelVersion: string | null;
    fallbackReason: string | null;
    createdDate: string;
}


export interface ReconciliationListResponse {
    items: ReconciliationListItem[];
    total: number;
    page: number;
    pageSize: number;
}


export interface ReconciliationDetailResponse {
    id: string;
    score: number;
    status: MatchStatus;
    reviewStatus: ReviewStatus;
    reviewNote: string | null;
    explanation: string | null;
    probability: number | null;
    predictionSource: PredictionSource | null;
    modelVersion: string | null;
    fallbackReason: string | null;
    transaction: {
        id: string;
        date: string;
        amount: number;
        description: string;
        reference: string | null;
        isReconciled: boolean;
    };
    invoice: {
        id: string;
        invoiceNumber: string;
        invoiceDate: string | null;
        partyName: string | null;
        amount: number;
        isReconciled: boolean;
    } | null;
    analysis: {
        amountMatch: number;
        dateMatch: number;
        contentMatch: number;
    };
}
