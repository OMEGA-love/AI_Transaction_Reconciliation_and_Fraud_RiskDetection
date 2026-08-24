import {
    useEffect,
    useState
}
from "react";


import {

    Button,
    message,
    Card,
    Row,
    Col,
    Statistic,
    Table,
    Tag

}
from "antd";


import {

    TransactionOutlined,
    DollarOutlined,
    CheckCircleOutlined,
    WarningOutlined

}
from "@ant-design/icons";


import {

    PieChart,
    Pie,
    Tooltip,
    ResponsiveContainer,
    Cell

}
from "recharts";


import api from "../api/axios";





export default function Dashboard(){



    const [overview,setOverview] =

        useState<any>(null);



    const [status,setStatus] =

        useState<any[]>([]);



    const [risk,setRisk] =

        useState<any>(null);



    const [riskTop,setRiskTop] =

        useState<any[]>([]);






    async function loadData(){


        const [

            overviewRes,

            statusRes,

            riskRes,

            riskTopRes


        ] = await Promise.all([



            api.get(
                "/dashboard/overview"
            ),



            api.get(
                "/dashboard/reconciliation-status"
            ),



            api.get(
                "/dashboard/risk-summary"
            ),



            api.get(
                "/dashboard/risk-top"
            )

        ]);



        setOverview(

            overviewRes.data

        );



        setStatus(

            statusRes.data

        );



        setRisk(

            riskRes.data

        );



        setRiskTop(

            riskTopRes.data

        );


    }






    async function runMatching(){


        try{


            const res =

                await api.post(

                    "/matching/run"

                );



            message.success(

                res.data.message

            );



            await loadData();



        }

        catch(error){


            message.error(

                "Chạy AI Matching lỗi"

            );


        }


    }







    useEffect(()=>{


        loadData();


    },[]);






    if(!overview)

    {

        return (

            <div>

                Loading...

            </div>

        )

    }







    const columns=[



        {

            title:"Nội dung",

            dataIndex:"description"


        },



        {

            title:"Số tiền",

            dataIndex:"amount",

            render:

            (v:number)=>

                v?.toLocaleString()

        },



        {

            title:"Risk",

            dataIndex:"riskLevel",

            render:

            (v:string)=>(


                <Tag

                color={

                    v==="HIGH"

                    ?

                    "red"

                    :

                    v==="MEDIUM"

                    ?

                    "orange"

                    :

                    "green"

                }

                >

                    {v}

                </Tag>


            )

        },



        {

            title:"Lý do",

            dataIndex:"reason"

        }



    ];







    return (


        <div

        style={{

            padding:20

        }}

        >



            <Row

            justify="space-between"

            align="middle"

            >


                <Col>


                    <h1>

                        AI Reconciliation Dashboard

                    </h1>


                </Col>



                <Col>


                    <Button

                    type="primary"

                    onClick={runMatching}

                    >

                        Chạy AI Matching

                    </Button>


                </Col>



            </Row>







            <Row gutter={16}>


                <Col span={6}>


                    <Card>


                        <Statistic

                        title="Tổng giao dịch"

                        value={

                            overview.totalTransaction

                        }

                        prefix={

                            <TransactionOutlined/>

                        }

                        />


                    </Card>


                </Col>





                <Col span={6}>


                    <Card>


                        <Statistic

                        title="Tổng tiền"

                        value={

                            overview.totalAmount

                            ?.toLocaleString()

                        }

                        prefix={

                            <DollarOutlined/>

                        }

                        />


                    </Card>


                </Col>





                <Col span={6}>


                    <Card>


                        <Statistic

                        title="Đã khớp"

                        value={

                            overview.matched

                        }

                        prefix={

                            <CheckCircleOutlined/>

                        }

                        />


                    </Card>


                </Col>





                <Col span={6}>


                    <Card>


                        <Statistic

                        title="Cần kiểm tra"

                        value={

                            overview.pending

                        }

                        prefix={

                            <WarningOutlined/>

                        }

                        />


                    </Card>


                </Col>



            </Row>








            <Row

            gutter={20}

            style={{

                marginTop:30

            }}

            >



                <Col span={12}>


                    <Card

                    title="Trạng thái đối chiếu"

                    >


                        <ResponsiveContainer

                        width="100%"

                        height={300}

                        >


                            <PieChart>


                                <Pie

                                data={status}

                                dataKey="value"

                                nameKey="name"

                                outerRadius={100}

                                label

                                >


                                {

                                status.map(

                                    (_,index)=>(

                                        <Cell

                                        key={index}

                                        />

                                    )

                                )

                                }


                                </Pie>



                                <Tooltip/>


                            </PieChart>



                        </ResponsiveContainer>


                    </Card>


                </Col>







                <Col span={12}>


                    <Card

                    title="AI Risk Summary"

                    >



                        <Row gutter={16}>


                            <Col span={8}>


                                <Statistic

                                title="HIGH"

                                value={

                                    risk?.high

                                }

                                />

                            </Col>



                            <Col span={8}>


                                <Statistic

                                title="MEDIUM"

                                value={

                                    risk?.medium

                                }

                                />

                            </Col>



                            <Col span={8}>


                                <Statistic

                                title="LOW"

                                value={

                                    risk?.low

                                }

                                />

                            </Col>



                        </Row>


                    </Card>


                </Col>


            </Row>









            <Card

            title="Top giao dịch rủi ro"

            style={{

                marginTop:30

            }}

            >


                <Table


                rowKey="id"


                columns={columns}


                dataSource={riskTop}


                pagination={false}


                />


            </Card>





        </div>


    );


}