import { useCallback, useEffect, useState } from "react";
import { Button, Card, message, Space, Table, Tag } from "antd";
import type { TablePaginationConfig } from "antd/es/table";
import { useNavigate } from "react-router-dom";

import api, { getApiErrorMessage } from "../api/axios";
import type {
    ReconciliationListItem,
    ReconciliationListResponse,
} from "../types/reconciliation";
import { getReviewStatusColor, getStatusColor } from "../utils/status";


export default function Reconciliation() {
    const [data, setData] = useState<ReconciliationListItem[]>([]);
    const [loading, setLoading] = useState(false);
    const [actionId, setActionId] = useState<string>();
    const [pagination, setPagination] = useState({ current: 1, pageSize: 20, total: 0 });
    const navigate = useNavigate();

    const load = useCallback(async (page = pagination.current, pageSize = pagination.pageSize) => {
        setLoading(true);
        try {
            const response = await api.get<ReconciliationListResponse>("/reconciliation", {
                params: { page, pageSize },
            });
            setData(response.data.items);
            setPagination({
                current: response.data.page,
                pageSize: response.data.pageSize,
                total: response.data.total,
            });
        } catch (error) {
            message.error(getApiErrorMessage(error, "Không tải được kết quả đối chiếu"));
        } finally {
            setLoading(false);
        }
    }, [pagination.current, pagination.pageSize]);

    async function review(id: string, action: "confirm" | "reject") {
        setActionId(id);
        try {
            const response = await api.post(`/reconciliation/${id}/${action}`);
            message.success(response.data.message);
            await load();
        } catch (error) {
            message.error(
                getApiErrorMessage(
                    error,
                    action === "confirm" ? "Xác nhận thất bại" : "Từ chối thất bại",
                ),
            );
        } finally {
            setActionId(undefined);
        }
    }

    useEffect(() => {
        void load(1, pagination.pageSize);
    }, []);

    function handleTableChange(nextPagination: TablePaginationConfig) {
        void load(nextPagination.current || 1, nextPagination.pageSize || 20);
    }

    const columns = [
        { title: "Transaction", dataIndex: "transactionId" },
        {
            title: "Invoice",
            dataIndex: "invoiceNumber",
            render: (value: string | null) => value || "—",
        },
        {
            title: "Tiền giao dịch",
            dataIndex: "transactionAmount",
            render: (value: number) => value.toLocaleString(),
        },
        {
            title: "Tiền hóa đơn",
            dataIndex: "invoiceAmount",
            render: (value: number | null) => value == null ? "—" : value.toLocaleString(),
        },
        {
            title: "Điểm đối chiếu",
            dataIndex: "score",
            render: (value: number, row: ReconciliationListItem) => (
                <Space direction="vertical" size={0}>
                    <span>{value.toFixed(2)}%</span>
                    <small>
                        {row.probability == null
                            ? "Điểm quy tắc"
                            : `Xác suất mô hình ${(row.probability * 100).toFixed(2)}%`}
                    </small>
                </Space>
            ),
        },
        {
            title: "Nguồn dự đoán",
            dataIndex: "predictionSource",
            render: (value: ReconciliationListItem["predictionSource"], row: ReconciliationListItem) => (
                <Space direction="vertical" size={0}>
                    <Tag color={value === "ML_MODEL" ? "geekblue" : "gold"}>
                        {value === "ML_MODEL"
                            ? "MÔ HÌNH ML"
                            : value === "RULE_FALLBACK"
                                ? "QUY TẮC DỰ PHÒNG"
                                : "CHƯA CÓ AUDIT"}
                    </Tag>
                    <small>{row.modelVersion || row.fallbackReason || "—"}</small>
                </Space>
            ),
        },
        {
            title: "Kết quả AI",
            dataIndex: "status",
            render: (value: ReconciliationListItem["status"]) => (
                <Tag color={getStatusColor(value)}>{value}</Tag>
            ),
        },
        {
            title: "Duyệt",
            dataIndex: "reviewStatus",
            render: (value: ReconciliationListItem["reviewStatus"]) => (
                <Tag color={getReviewStatusColor(value)}>{value}</Tag>
            ),
        },
        {
            title: "Thao tác",
            render: (_: unknown, row: ReconciliationListItem) => (
                <Space>
                    <Button onClick={() => navigate(`/reconciliation/${row.id}`)}>
                        Chi tiết
                    </Button>
                    <Button
                        type="primary"
                        loading={actionId === row.id}
                        disabled={!row.invoiceId || row.reviewStatus === "CONFIRMED"}
                        onClick={() => void review(row.id, "confirm")}
                    >
                        Xác nhận
                    </Button>
                    <Button
                        danger
                        loading={actionId === row.id}
                        disabled={row.reviewStatus === "REJECTED"}
                        onClick={() => void review(row.id, "reject")}
                    >
                        Từ chối
                    </Button>
                </Space>
            ),
        },
    ];

    return (
        <Card title="Kết quả AI đối chiếu">
            <Table<ReconciliationListItem>
                rowKey="id"
                loading={loading}
                columns={columns}
                dataSource={data}
                pagination={pagination}
                onChange={handleTableChange}
                scroll={{ x: 1450 }}
            />
        </Card>
    );
}
