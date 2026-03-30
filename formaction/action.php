<?php 
//Barot,P. (2023) College of Business
//Purpose of this action page is to handle the inquiry form of the course
//Facebook API, Recaptcha, Email, Salesforce, Pardot

//START PHPmailer library and variables
use PHPMailer\PHPMailer\PHPMailer;
use PHPMailer\PHPMailer\Exception;	
ini_set('display_errors', 1);
ini_set('display_startup_errors', 1);
error_reporting(E_ALL);

require __DIR__ . '/vendor/phpmailer/Exception.php';
require __DIR__ . '/vendor/phpmailer/PHPMailer.php';
require __DIR__ . '/vendor/phpmailer/SMTP.php';

date_default_timezone_set('America/New_York');
$cc = "cobanalytics@fiu.edu";
$referer = $_SERVER['HTTP_REFERER'];
if (strpos($referer, '?') !== false) {
    $refersymbol = '&';
} else {
    $refersymbol = '?';
}
//END PHPmailer library and variables 
if (!$_POST) {
    header('Location: ' . $_SERVER['HTTP_REFERER'] . $refersymbol . 'status=failed_post');
    exit;
}
else{
    require_once $_SERVER['DOCUMENT_ROOT'] . '/_assets/php/recaptcha.class.php';

    //Start recaptcha
    
    // Recaptcha class usage
    $secret = "6LcwA9IaAAAAAGG0JfFA6uETJss4IZtzmeJwP11Y";
    $ipaddr = $_SERVER['REMOTE_ADDR'];
    $recaptcha = $_POST['google_re'];
    //echo "ipaddr: " . $ipaddr;
    //echo "reCAPTCHA Value: " . $recaptcha;
    $recaptchaVerifier = new reCAPTCHA($secret, $ipaddr, $recaptcha);
    $result = $recaptchaVerifier->verify();
    $recaptcha_threshold = 0.7;
    if (strlen($recaptcha) > 0) {
        if (isset($_POST['phone2_additional']) && !empty($_POST['phone2_additional'])) {
		        header('Location: ' . $_SERVER['HTTP_REFERER'] . $refersymbol . 'status=sent_hp');
                exit;    
		}
        if ((!$result['success'] || ($result['score'] <=$recaptcha_threshold)) && $_SERVER["REQUEST_METHOD"] == "POST") {
        //if (!$result['success']) {
            //header('Location: ' . $_SERVER['HTTP_REFERER'] . $refersymbol . 'status=failed_recaptcha');
            //exit;
        
        	$remoteaddress=$_SERVER['REMOTE_ADDR'];
        	//$postedarray=print_r($_POST, true);
        	//$postedarray1=nl2br($postedarray);
        	$postedarray=$_POST;
        	$tableHtml = '<table border="1">';
            foreach ($postedarray as $key => $value) {
                $tableHtml .= '<tr><td>' . $key . '</td><td>' . $value . '</td></tr>';
            }
            $tableHtml .= '</table>';
            $mail = new PHPMailer;
            $mail->isSMTP();
            $mail->SMTPDebug = 0;
            $mail->Host = 'smtpout.fiu.edu';
            $mail->Port = 25;
            $mail->SMTPAuth = false;
            $mail->setFrom('cobma@fiu.edu', 'FIU Business');
            $mail->addAddress('yakimenc@fiu.edu');
            $mail->addAddress('cobwebmaster@fiu.edu');
            $mail->addAddress('pbarot@fiu.edu');
            $mail->addAddress('cobsf@fiu.edu');
            $mail->AddCC($cc);
            $mail->Subject = "ReCAPTCHA Error(any other error)";
            $mail->CharSet = 'UTF-8';
            $mail->Encoding = 'base64';
            $mail->isHTML(true);
            $resultout = json_encode($result, JSON_PRETTY_PRINT);
            $mail->Body = <<<EOT
            		User IP: {$remoteaddress} <br/>
                    <p>There was in issue with ReCAPTCHA from google.</p>
                    <p>{$resultout}</p>
                    $tableHtml
EOT;
            //send the message, check for errors
            if (!$mail->send()) {
                header('Location: ' . $_SERVER['HTTP_REFERER'] . $refersymbol . 'status=failed_recaptcha_failed');
                exit;
            } else{
                header('Location: ' . $_SERVER['HTTP_REFERER'] . $refersymbol . 'status=failed_recaptcha');
                exit;
            }
            unset($mail);
		}
    	else{
            //Start Facebook Conversion API 
            require_once $_SERVER['DOCUMENT_ROOT'] . '/_assets/php/facebook.class.php';
            $first_name = $_POST['contact_first_name'];
            $last_name = $_POST['contact_last_name'];
            $contact_company = $_POST['contact_company'];
            $contact_title = $_POST['contact_title'];
            $contact_email = $_POST['contact_email'];
            $phone = $_POST['contact_phone'];
            $zip = $_POST['contact_zip'];
        	$term = $_POST['term'];
        	$comments = $_POST['contact_comments'];
        	$international_student =$_POST["contact_international_student"];
            $useragent =  $_SERVER["HTTP_USER_AGENT"];
            $event_name = "CompleteRegistration";
            //$firstCall = new ContactForm($first_name,$last_name,$contact_email,$phone,$zip,$term,$comments,$international_student,$useragent);
            $firstCall = new ContactForm($first_name,$last_name,$contact_company,$contact_title,$contact_email,$phone,$zip,$term,$comments,$international_student,$useragent);
            $secondCall = new Analytics();
            
            $complete_registration_data = $secondCall->completeregistrationdata($event_name);
            $thirdCall = new Facebook();
            $answer = $thirdCall->facebookPixel($complete_registration_data);
            
        	//End Facebook Conversion API 
        	//Start of Salesforce
        	
        	require_once $_SERVER['DOCUMENT_ROOT'] . '/_assets/php/salesforce.class.php';
            header('Access-Control-Allow-Origin: *somedomain if needed*');
        	$userName = "472000049757500";
        	$passKey = "E2hBQN3bapDSibvceMky9upTStaKeNAK";
        	$username = "SFCOB";
        	$password = "U8I29lGulNB8tOS3LrE8eHMPXO";
        	$host = "https://useastapi.radiusbycampusmgmt.com/crm/webservice/";
        	$module = "Contacts";
    		$data = file_get_contents('php://input');
    		$dataurl = urldecode($data);
    		$fields = explode("&",$dataurl);
        	$data = array();
    		for($i=0;$i<sizeof($fields);$i++)
    		{
    			$field = explode("=",$fields[$i]);
    			$data[$field[0]]=$field[1];
    		}
        	$fourthcall = new Salesforce($userName,$passKey,$host,$module);
        	$salesforce = $fourthcall->sendToSalesforce($firstCall);
        	$salesforceresponse = $fourthcall->salesforce($username,$password);
        	$salesforceresponsearray=json_decode($salesforceresponse,true);
        	
    	    //End of Salesforce
    	    //Start of Pardot
    
    		$call="https://go.business.fiu.edu/l/948092/2022-03-21/9ts5d";
    		$curl = curl_init($call);
    		curl_setopt($curl, CURLOPT_HTTPHEADER, array('Content-Type: application/json','Connection: Keep-Alive'));
    		curl_setopt($curl, CURLOPT_HTTPAUTH, CURLAUTH_DIGEST);
    		curl_setopt($curl, CURLOPT_RETURNTRANSFER, true);
    		curl_setopt($curl, CURLOPT_POST, true);
    		curl_setopt($curl, CURLOPT_POSTFIELDS, serialize($salesforce));
    		$curl_other_response = curl_exec($curl);
    	    //End of Pardot
    	    if($salesforceresponsearray['code']==201){
    	        header('Location: ' . $_SERVER['HTTP_REFERER'] . $refersymbol . 'status=sent');
                exit; 
    	    }else{
    	        header('Location: ' . $_SERVER['HTTP_REFERER'] . $refersymbol . 'status=failed_Salesforce_sent');
                exit;
    	    }
			/*if($salesforceresponsearray['code']==201){
                $mail = new PHPMailer;
                $mail->isSMTP();
                //Enable SMTP debugging
                // 0 = off (for production use)
                // 1 = client messages
                // 2 = client and server messages
                $mail->SMTPDebug = 0;
                $mail->Host = 'smtpout.fiu.edu';
                $mail->Port = 25;
                $mail->SMTPAuth = false;
                $mail->SMTPAutoTLS = false;
                $mail->setFrom('chapman@fiu.edu', 'FIU Chapman Graduate School of Business');
                $mail->addAddress($_POST['contact_email'], $_POST['contact_first_name']);
                $mail->Subject = "Thank you for your inquiry.";
                $mail->CharSet = 'UTF-8';
                $mail->Encoding = 'base64';
                $mail->isHTML(true);
                $mail->Body = <<<EOT
					Dear {$_POST['contact_first_name']},<br />
					<br />
					<br />
					Thank you for your interest in the FIU Chapman Graduate School of Business.  One of our team members will get back to you shortly to answer your questions and to provide you with guidance through this exciting part of your educational and career development.<br />
					<br />
					In the meantime, we invite you to explore some valuable resources:
					<ul>
					<li> <a href="https://business.fiu.edu/academics/graduate/" target="_blank">All our graduate programs and certificates</a></li>
					<li> <a href="https://business.fiu.edu/academics/graduate/financial-aid/">Financial aid</a></li>
					<li> <a href="https://business.fiu.edu/academics/graduate/insights/">Insights articles</a></li>
					</ul>
					We look forward to connecting with you.<br/>
					</br/>Sincerely, <br />
					The FIU Chapman Graduate School of Business Advising and Admissions Team<br />
					<br />
					<br />
					Florida International University<br />
					College of Business<br />
					11200 S.W. 8th St., <br />
					Miami, FL 33199<br />
					<br />
					<br />
					If we can provide any information in the interim, please call <a href="tel:3053480148">305.348.0148</a> or email <a href="mailto:chapman@fiu.edu">chapman@fiu.edu</a>.
EOT;
                //send the message, check for errors
                if (!$mail->send()) {
                    //echo 'Sorry, something went wrong. Please try again later. ' . $mail->ErrorInfo;
                    header('Location: ' . $_SERVER['HTTP_REFERER'] . $refersymbol . 'status=failed');
                    exit;
                } else {
                    header('Location: ' . $_SERVER['HTTP_REFERER'] . $refersymbol . 'status=sent');
                    exit;
                }
                unset($mail);
			}
			else{
				$remoteaddress=$_SERVER['REMOTE_ADDR'];
                $mail = new PHPMailer;
                $mail->isSMTP();
                $mail->SMTPDebug = 0;
                $mail->Host = 'smtpout.fiu.edu';
                $mail->Port = 25;
                $mail->SMTPAuth = false;
                $mail->setFrom('cobma@fiu.edu', 'FIU Business');
                $mail->addAddress('yakimenc@fiu.edu');
                $mail->addAddress('vliy@fiu.edu');
                $mail->AddCC($cc);
			    $mail->AddBCC($bcc);
                $mail->Subject = "case Creation Error ($salesforceresponse.message != complete)";
                $mail->CharSet = 'UTF-8';
                $mail->Encoding = 'base64';
                $mail->isHTML(true);
                $mail->Body = <<<EOT
						User IP: {$remoteaddress} <br/>
						Salesforce Response:
						{$salesforceresponse}
						<br/>
						User Agent:{$user_agent}<br/>
						JSON sent to Salesforce:{$salesforceresponse}<br/>
						This is the information that was sent to salesforce:</p>
						<p>The information below is for diagnostic purposes:</p>
						{$salesforceresponse}
EOT;
                //send the message, check for errors
                if (!$mail->send()) {
                    //echo 'Sorry, something went wrong. Please try again later. ' . $mail->ErrorInfo;
                    header('Location: ' . $_SERVER['HTTP_REFERER'] . $refersymbol . 'status=failed_Salesforce_failed');
                    exit;
                } else {
                    header('Location: ' . $_SERVER['HTTP_REFERER'] . $refersymbol . 'status=failed_Salesforce_sent');
                    exit;
                }
                unset($mail);
		    }*/
        }
    }
    else{
        	$remoteaddress=$_SERVER['REMOTE_ADDR'];
        	//$postedarray=print_r($_POST, true);
        	//$postedarray1=nl2br($postedarray);
        	$postedarray=$_POST;
        	$tableHtml = '<table border="1">';
            foreach ($postedarray as $key => $value) {
                $tableHtml .= '<tr><td>' . $key . '</td><td>' . $value . '</td></tr>';
            }
            $tableHtml .= '</table>';
            $mail = new PHPMailer;
            $mail->isSMTP();
            $mail->SMTPDebug = 0;
            $mail->Host = 'smtpout.fiu.edu';
            $mail->Port = 25;
            $mail->SMTPAuth = false;
            $mail->setFrom('cobma@fiu.edu', 'FIU Business');
            $mail->addAddress('yakimenc@fiu.edu');
            $mail->addAddress('cobwebmaster@fiu.edu');
            $mail->addAddress('pbarot@fiu.edu');
            $mail->AddCC($cc);
            $mail->Subject = "ReCAPTCHA Error(any other error)";
            $mail->CharSet = 'UTF-8';
            $mail->Encoding = 'base64';
            $mail->isHTML(true);
            $mail->Body = <<<EOT
            		User IP: {$remoteaddress} <br/>
                    <p>There was in issue with ReCAPTCHA from google.</p>
                    $tableHtml
EOT;
            //send the message, check for errors
            if (!$mail->send()) {
                header('Location: ' . $_SERVER['HTTP_REFERER'] . $refersymbol . 'status=failed_recaptcha_failed');
                exit;
            } else{
                header('Location: ' . $_SERVER['HTTP_REFERER'] . $refersymbol . 'status=failed_recaptcha');
                exit;
            }
            unset($mail);
    }
}
?> 
