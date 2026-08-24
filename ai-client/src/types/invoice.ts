import type { MatchStatus, PredictionSource } from "./reconciliation";


export interface InvoiceSaveResponse {
    message: string;
    invoice: {
        id: string;
        invoiceNumber: string;
        invoiceDate: string | null;
        partyName: string | null;
        amount: number;
        isReconciled: boolean;
        createdDate: string;
    };
    matching: {
        reconciliationId: string;
        transactionId: string;
        score: number;
        status: MatchStatus;
        probability: number | null;
        predictionSource: PredictionSource;
        modelVersion: string | null;
        fallbackReason: string | null;
    } | null;
}
