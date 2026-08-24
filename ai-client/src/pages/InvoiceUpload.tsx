import {
    useState
} from "react";


import {
    Button,
    Card,
    Upload,
    message,
    Descriptions,
    Image,
    Space
}
from "antd";


import {
    UploadOutlined,
    SaveOutlined
}
from "@ant-design/icons";


import api, { getApiErrorMessage } from "../api/axios";
import type { InvoiceSaveResponse } from "../types/invoice";



export default function InvoiceUpload(){


    const [loading,setLoading] =
        useState(false);


    const [saving,setSaving] =
        useState(false);


    const [result,setResult] =
        useState<any>();


    const [preview,setPreview] =
        useState<string>();



    // =========================
    // Upload + OCR
    // =========================

    async function handleUpload(
        file:any
    ){


        const formData =
            new FormData();


        formData.append(
            "file",
            file
        );


        setLoading(true);



        try{


            const response =
                await api.post(

                    "/ocr/invoice",

                    formData,

                    {

                        headers:{

                            "Content-Type":
                                "multipart/form-data"

                        }

                    }

                );



            setResult(
                response.data.data
            );



            setPreview(
                URL.createObjectURL(file)
            );



            message.success(
                "OCR thành công"
            );


        }
        catch(error:unknown){


            message.error(
                getApiErrorMessage(error, "OCR thất bại")
            );


        }
        finally{


            setLoading(false);


        }


        return false;

    }





    // =========================
    // Save Invoice
    // =========================

    async function saveInvoice(){


        if(!result)
        {

            message.warning(
                "Chưa có dữ liệu OCR"
            );

            return;

        }



        setSaving(true);



        try{


            const response = await api.post<InvoiceSaveResponse>(

                "/invoice/save",

                result

            );



            message.success(
                response.data.message
            );


        }
        catch(error:unknown){


            message.error(
                getApiErrorMessage(error, "Lưu hóa đơn thất bại")
            );


        }
        finally{


            setSaving(false);


        }

    }





    return (

        <div

        style={{

            padding:30

        }}

        >


            <h1>

                Upload Invoice OCR

            </h1>



            <Card>


                <Upload

                    accept="image/jpeg,image/png,image/webp,image/tiff"

                    beforeUpload={
                        handleUpload
                    }

                    showUploadList={false}

                >


                    <Button

                    icon={
                        <UploadOutlined/>
                    }

                    loading={
                        loading
                    }

                    >

                        Chọn ảnh hóa đơn

                    </Button>


                </Upload>



            </Card>




            {
                result &&

                <>



                <Card

                title="Preview"

                style={{

                    marginTop:20

                }}

                >


                    {
                        preview &&

                        <Image

                            width={300}

                            src={preview}

                        />

                    }


                </Card>





                <Card

                title="OCR Result"

                style={{

                    marginTop:20

                }}

                >


                    <Descriptions

                    bordered

                    column={1}

                    >


                        <Descriptions.Item

                        label="Số hóa đơn"

                        >

                        {
                            result.invoice_number
                            ||
                            "-"
                        }

                        </Descriptions.Item>



                        <Descriptions.Item

                        label="Ngày hóa đơn"

                        >

                        {
                            result.invoice_date
                            ||
                            "-"
                        }

                        </Descriptions.Item>




                        <Descriptions.Item

                        label="Nhà cung cấp"

                        >

                        {
                            result.party_name
                            ||
                            "-"
                        }

                        </Descriptions.Item>




                        <Descriptions.Item

                        label="Tổng tiền"

                        >

                        {
                            result.amount
                            ||
                            0
                        }

                        </Descriptions.Item>



                    </Descriptions>




                    <Space

                    style={{

                        marginTop:20

                    }}

                    >


                        <Button

                        type="primary"

                        icon={
                            <SaveOutlined/>
                        }

                        loading={
                            saving
                        }

                        onClick={
                            saveInvoice
                        }

                        >

                            Lưu hóa đơn

                        </Button>



                    </Space>



                </Card>


                </>

            }



        </div>

    );

}
