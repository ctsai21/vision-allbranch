/*
 * To change this license header, choose License Headers in Project Properties.
 * To change this template file, choose Tools | Templates
 * and open the template in the editor.
 */
package mspreceiver;

import javax.jms.*;  
import javax.naming.InitialContext;  
import java.util.Properties;
import java.io.File;
import java.io.FileInputStream;
import java.io.Console;
import java.io.IOException;
import java.util.logging.Level;
import java.util.logging.Logger;
import javax.naming.NamingException;

/**
 *
 * @author rturcios
 */
public class MSPReceiver {  
    public static void main(String[] args) {
        try { 
            if (args.length != 1)
            {
                String msg = "Need environment (test|ops|dev) via cmd line!";
                System.out.println(msg);
                System.exit(1);
            }
            String env = args[0].toLowerCase();
            String propFile;
            System.out.println("Using MSP env: " + env);
            switch(env)
            {
                case "ops":
                    propFile = "jndi-ops.properties";
                    break;
                case "test":
                    propFile = "jndi-test.properties";
                    break;
                case "dev":
                    propFile = "jndi-dev.properties";
                    break;
                default:
                    String msg = "Invalid environment (" + args[0] + ") ";
                    msg += ", using default file!";
                    System.out.println(msg);
                    propFile = "jndi.properties";
            }
            File file = new File(propFile);
            FileInputStream fileInput = new FileInputStream(file);
            Properties prop = new Properties();
            prop.load(fileInput);
            fileInput.close();
            //1) Create and start connection
            InitialContext ctx=new InitialContext(prop);
            TopicConnectionFactory f=(TopicConnectionFactory)ctx.lookup("PRIMARYTCF");
            //Prompt user for password
//            System.out.println("Connecting to MSP as user DCD.");
//            Console console = System.console();
//            char[] password = console.readPassword("Enter password: ");  
//            String passwd = new String(password);
            
//            TopicConnection con=f.createTopicConnection("DCD",passwd); 
            TopicConnection con=f.createTopicConnection("DCD",prop.getProperty("java.naming.security.credentials"));   
            //2) create topic session  
            TopicSession ses=con.createTopicSession(false, Session.AUTO_ACKNOWLEDGE);  
            //3) get the Topic object  
            Topic t=(Topic)ctx.lookup("DCD");  
            //4)create TopicSubscriber  
            TopicSubscriber receiver=ses.createSubscriber(t);  
              
            //5) create listener object  
            MyListener listener=new MyListener();  
              
            //6) register the listener object with subscriber  
            receiver.setMessageListener(listener);  
            con.start(); 
                          
            System.out.println("Subscriber is ready, waiting for messages...");
            System.out.print("Subscribed to MSP venue: ");
            System.out.println(prop.getProperty("java.naming.provider.url"));
            System.out.println("press Ctrl+c to shutdown...");
            
            // Setup shutdown hook
            Runtime.getRuntime().addShutdownHook(new Thread() {
            @Override
                public void run() {
                    try
                    {
                        System.out.println("Starting Shutdown");
                        listener.exit();
                        System.out.println("Shutdown 1");
                        receiver.close();
                        System.out.println("Shutdown 2");
                        ses.close();
                        System.out.println("Shutdown 3");
                        con.close();
                        System.out.println("Shutdown 4");
                        ctx.close();
                        System.out.println("Shutdown Complete");
                    }
                    catch(JMSException | NamingException e)
                    {
                        System.out.println(e);
                    }
                }   
            });
            while(true){                  
                Thread.sleep(1000);  
            }  
        }catch(IOException | InterruptedException | JMSException | NamingException e){
            System.out.println(e);
            System.exit(1);
        }  
    }   
  
}  
