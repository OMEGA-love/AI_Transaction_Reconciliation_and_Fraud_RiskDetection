import { useEffect, useState } from "react";
import { Alert, Button, Card, Col, Descriptions, Row, Statistic, Tag, message } from "antd";
import { useNavigate, useParams } from "react-router-dom";

import api, { getApiErrorMessage } from "../api/axios";
import type { ReconciliationDetailResponse } from "../types/reconciliation";
import { getReviewStatusColor, getStatusColor } from "../utils/status";


export default function ReconciliationDetail() {
    const { id } = useParams();
    const navigate = useNavigate();
    const [data, setData] = useState<ReconciliationDetailResponse>();
    const [error, setError] = useState<string>();

    useEffect(() => {
        if (!id) {
            setError("Thiếu mã kết quả đối chiếu");
            return;
        }
        api.get<ReconciliationDetailResponse>(`/reconciliation/${id}`)
            .then(response => setData(response.data))
            .catch(requestError => {
                const errorMessage = getApiErrorMessage(
                    requestError,
                    "Không tải được chi tiết đối chiếu",
                );
                setError(errorMessage);
                message.error(errorMessage);
            });
    }, [id]);

    if (error) {
        return <Alert type="error" showIcon message={error} />;
    }
    if (!data) {
        return <div>Loading...</div>;
    }

    return (
        <Card title="Chi tiết đối chiếu AI">
            <Row gutter={20}>
                <Col span={8}>
                    <Card><Statistic title="AI Score" value={data.score} suffix="%" /></Card>
                </Col>
                <Col span={8}>
                    <Card>
                        <Tag color={getStatusColor(data.status)}>{data.status}</Tag>
                    </Card>
                </Col>
                <Col span={8}>
                    <Card>
                        <Tag color={getReviewStatusColor(data.reviewStatus)}>
                            {data.reviewStatus}
                        </Tag>
                    </Card>
                </Col>
            </Row>

            <Card title="Thông tin đối chiếu" style={{ marginTop: 20 }}>
                <Descriptions bordered column={2}>
                    <Descriptions.Item label="Nguồn dự đoán">
                        <Tag color={data.predictionSource === "ML_MODEL" ? "geekblue" : "gold"}>
                            {data.predictionSource === "ML_MODEL"
                                ? "MÔ HÌNH ML"
                                : data.predictionSource === "RULE_FALLBACK"
                                    ? "QUY TẮC DỰ PHÒNG"
                                    : "CHƯA CÓ AUDIT"}
                        </Tag>
                    </Descriptions.Item>
                    <Descriptions.Item label="Phiên bản mô hình">
                        {data.modelVersion || "—"}
                    </Descriptions.Item>
                    <Descriptions.Item label="Xác suất mô hình">
                        {data.probability == null ? "—" : `${(data.probability * 100).toFixed(2)}%`}
                    </Descriptions.Item>
                    <Descriptions.Item label="Lý do fallback">
                        {data.fallbackReason || "—"}
                    </Descriptions.Item>
                    <Descriptions.Item label="Giao dịch">
                        {data.transaction.id}
                    </Descriptions.Item>
                    <Descriptions.Item label="Số tiền giao dịch">
                        {data.transaction.amount.toLocaleString()}
                    </Descriptions.Item>
                    <Descriptions.Item label="Hóa đơn">
                        {data.invoice?.invoiceNumber || "—"}
                    </Descriptions.Item>
                    <Descriptions.Item label="Số tiền hóa đơn">
                        {data.invoice ? data.invoice.amount.toLocaleString() : "—"}
                    </Descriptions.Item>
                    <Descriptions.Item label="Giải thích" span={2}>
                        {data.explanation || "—"}
                    </Descriptions.Item>
                    <Descriptions.Item label="Ghi chú duyệt" span={2}>
                        {data.reviewNote || "—"}
                    </Descriptions.Item>
                </Descriptions>
            </Card>

            <Card title="AI Analysis" style={{ marginTop: 20 }}>
                <Row gutter={20}>
                    <Col span={8}>
                        <Statistic title="Amount Match" value={data.analysis.amountMatch} suffix="%" />
                    </Col>
                    <Col span={8}>
                        <Statistic title="Date Match" value={data.analysis.dateMatch} suffix="%" />
                    </Col>
                    <Col span={8}>
                        <Statistic title="Content Match" value={data.analysis.contentMatch} suffix="%" />
                    </Col>
                </Row>
            </Card>

            <Button style={{ marginTop: 20 }} onClick={() => navigate(-1)}>
                Quay lại
            </Button>
        </Card>
    );
}
