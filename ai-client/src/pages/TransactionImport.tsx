import {
    useState
}
from "react";


import {

    Button,

    Card,

    Upload,

    message

}
from "antd";


import {

    UploadOutlined

}
from "@ant-design/icons";


import api, { getApiErrorMessage } from "../api/axios";





export default function TransactionImport(){



    const [file,setFile] =

        useState<any>();





    async function handleUpload(){



        if(!file){


            message.warning(

                "Chọn file trước"

            );


            return;

        }




        const formData =

            new FormData();



        formData.append(

            "file",

            file

        );





        try{


            const res =

                await api.post(

                    "/transaction/import",

                    formData

                );



            message.success(

                res.data.message

            );



        }

        catch(error:unknown){


            message.error(

                getApiErrorMessage(error, "Import thất bại")

            );

        }

    }






    return (


        <Card

        title="Import sao kê ngân hàng"

        >


            <Upload

            beforeUpload={

                file=>{


                    setFile(file);


                    return false;

                }

            }

            maxCount={1}

            accept=".xlsx,application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"

            >


                <Button

                icon={

                    <UploadOutlined/>

                }

                >

                    Chọn file Excel

                </Button>



            </Upload>




            <Button

            type="primary"

            style={{

                marginTop:20

            }}

            onClick={handleUpload}

            >

                Import

            </Button>



        </Card>

    );

}
