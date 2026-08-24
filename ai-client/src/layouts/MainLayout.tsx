import {

    Layout,

    Menu

}
from "antd";


import {

    Outlet,

    useNavigate

}
from "react-router-dom";


import {

    DashboardOutlined,

    UploadOutlined,

    FileSearchOutlined,

    WarningOutlined,

    BankOutlined

}
from "@ant-design/icons";



const {

    Header,

    Sider,

    Content

}
=
Layout;




export default function MainLayout(){



    const navigate = useNavigate();



    const items = [


        {


            key:"/",


            icon:

                <DashboardOutlined/>,


            label:"Dashboard",


            onClick:()=>navigate("/")


        },



        {


            key:"invoice-upload",


            icon:

                <UploadOutlined/>,


            label:"Upload Invoice",


            onClick:()=>navigate(
                "/invoice-upload"
            )


        },



        {


            key:"transaction-import",


            icon:

                <BankOutlined/>,


            label:"Import sao kê",


            onClick:()=>navigate(
                "/transaction-import"
            )


        },



        {


            key:"reconciliation",


            icon:

                <FileSearchOutlined/>,


            label:"Reconciliation",


            onClick:()=>navigate(
                "/reconciliation"
            )


        },



        {


            key:"risk",


            icon:

                <WarningOutlined/>,


            label:"Risk Analysis",


            onClick:()=>navigate(
                "/risk"
            )


        }


    ];





    return (


        <Layout

        style={{

            minHeight:"100vh"

        }}

        >



            <Sider>


                <div

                style={{

                    color:"#fff",

                    fontSize:18,

                    fontWeight:700,

                    padding:20

                }}

                >

                    AI Finance

                </div>




                <Menu

                theme="dark"

                mode="inline"

                items={items}

                />


            </Sider>





            <Layout>



                <Header

                style={{

                    background:"#fff",

                    fontSize:18,

                    fontWeight:600

                }}

                >

                    AI Reconciliation Platform

                </Header>





                <Content

                style={{

                    margin:20,

                    background:"#fff",

                    padding:20

                }}

                >


                    <Outlet/>


                </Content>



            </Layout>



        </Layout>


    );

}