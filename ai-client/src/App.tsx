import {

    BrowserRouter,

    Routes,

    Route

}
from "react-router-dom";


import ErrorBoundary
from "./components/ErrorBoundary";


import MainLayout
from "./layouts/MainLayout";



import Dashboard
from "./pages/Dashboard";


import InvoiceUpload
from "./pages/InvoiceUpload";


import TransactionImport
from "./pages/TransactionImport";


import Reconciliation
from "./pages/Reconciliation";


import ReconciliationDetail
from "./pages/ReconciliationDetail";


import RiskAnalysis
from "./pages/RiskAnalysis";




function App(){


    return (

        <ErrorBoundary>


            <BrowserRouter>


                <Routes>


                    <Route

                    element={

                        <MainLayout/>

                    }

                    >



                        <Route

                        path="/"

                        element={

                            <Dashboard/>

                        }

                        />




                        <Route

                        path="/invoice-upload"

                        element={

                            <InvoiceUpload/>

                        }

                        />





                        <Route

                        path="/transaction-import"

                        element={

                            <TransactionImport/>

                        }

                        />





                        <Route

                        path="/reconciliation"

                        element={

                            <Reconciliation/>

                        }

                        />





                        <Route

                        path="/reconciliation/:id"

                        element={

                            <ReconciliationDetail/>

                        }

                        />





                        <Route

                        path="/risk"

                        element={

                            <RiskAnalysis/>

                        }

                        />



                    </Route>


                </Routes>


            </BrowserRouter>


        </ErrorBoundary>

    );

}


export default App;