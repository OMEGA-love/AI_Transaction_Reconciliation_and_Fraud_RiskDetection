import React from "react";


class ErrorBoundary 
extends React.Component<any, any>{


    constructor(props:any){

        super(props);

        this.state = {

            hasError:false

        };

    }



    static getDerivedStateFromError(){

        return {

            hasError:true

        };

    }



    componentDidCatch(
        error:any
    ){

        console.error(
            error
        );

    }



    render(){


        if(this.state.hasError){


            return (

                <div
                style={{
                    padding:30
                }}
                >

                    Có lỗi xảy ra trong ứng dụng

                </div>

            );

        }



        return this.props.children;


    }

}


export default ErrorBoundary;