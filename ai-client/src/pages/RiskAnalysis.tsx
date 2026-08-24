import { useEffect, useState } from "react";
import { Alert, Card, message, Space, Table, Tag } from "antd";

import api, { getApiErrorMessage } from "../api/axios";
import type { PredictionSource } from "../types/reconciliation";


interface RiskTransaction {
    id: string;
    description: string;
    amount: number;
    riskScore: number;
    riskLevel: "LOW" | "MEDIUM" | "HIGH";
    reason: string;
    anomalyScore: number | null;
    isAnomaly: boolean | null;
    predictionSource: PredictionSource;
    modelVersion: string | null;
    fallbackReason: string | null;
}


export default function RiskAnalysis() {
    const [data, setData] = useState<RiskTransaction[]>([]);
    const [loading, setLoading] = useState(false);
    const [error, setError] = useState<string>();

    useEffect(() => {
        setLoading(true);
        api.get<RiskTransaction[]>("/risk/transactions")
            .then(response => {
                setData(response.data);
                setError(undefined);
            })
            .catch(requestError => {
                const errorMessage = getApiErrorMessage(
                    requestError,
                    "Không tải được kết quả phân tích rủi ro",
                );
                setError(errorMessage);
                message.error(errorMessage);
            })
            .finally(() => setLoading(false));
    }, []);

    const columns = [
        { title: "Nội dung", dataIndex: "description" },
        {
            title: "Số tiền",
            dataIndex: "amount",
            render: (value: number) => value.toLocaleString(),
        },
        {
            title: "Risk Score",
            dataIndex: "riskScore",
            render: (value: number) => <b>{value.toFixed(2)}</b>,
        },
        {
            title: "Mức độ",
            dataIndex: "riskLevel",
            render: (value: RiskTransaction["riskLevel"]) => (
                <Tag color={value === "HIGH" ? "red" : value === "MEDIUM" ? "orange" : "green"}>
                    {value}
                </Tag>
            ),
        },
        {
            title: "Nguồn phân tích",
            dataIndex: "predictionSource",
            render: (value: PredictionSource, row: RiskTransaction) => (
                <Space direction="vertical" size={0}>
                    <Tag color={value === "ML_MODEL" ? "geekblue" : "gold"}>
                        {value === "ML_MODEL" ? "MÔ HÌNH BẤT THƯỜNG" : "QUY TẮC DỰ PHÒNG"}
                    </Tag>
                    <small>{row.modelVersion || row.fallbackReason || "—"}</small>
                </Space>
            ),
        },
        {
            title: "Anomaly score",
            dataIndex: "anomalyScore",
            render: (value: number | null, row: RiskTransaction) => (
                value == null ? "—" : `${value.toFixed(6)}${row.isAnomaly ? " • Bất thường" : ""}`
            ),
        },
        { title: "Lý do", dataIndex: "reason", render: (value: string) => value || "—" },
    ];

    return (
        <div style={{ padding: 30 }}>
            {error && <Alert type="error" showIcon message={error} style={{ marginBottom: 16 }} />}
            <Card title="AI Risk Analysis">
                <Table<RiskTransaction>
                    rowKey="id"
                    loading={loading}
                    columns={columns}
                    dataSource={data}
                    scroll={{ x: 1200 }}
                />
            </Card>
        </div>
    );
}
