/*
 * To change this license header, choose License Headers in Project Properties.
 * To change this template file, choose Tools | Templates
 * and open the template in the editor.
 */
package mspreceiver;

/**
 *
 * @author rturcios
 */
import javax.jms.*;
import java.io.*;
import javax.xml.parsers.*;
import java.sql.Connection;
import java.sql.DriverManager;
import java.sql.PreparedStatement;
import java.sql.SQLException;
import java.sql.Timestamp;
import java.text.ParseException;
import java.text.SimpleDateFormat;
import org.xml.sax.SAXException;
import org.w3c.dom.Document;
import org.xml.sax.InputSource;
import java.io.File;
import java.io.FileNotFoundException;
import java.util.Scanner;

public class MyListener implements MessageListener {
    private static Connection dbConn = null;
    private static String user = "";
    private static String pw = "";
    private static String dbEp = "";
    
    public MyListener(){
        getDbInfo();
        dbConnect();    
    }
    
    public void exit(){
        dbDisconnect();
    }
    
    private void getDbInfo(){
        try{
            File dbCred = new File("aws_db_credentials.txt");
            Scanner reader = new Scanner(dbCred);
            user = reader.nextLine();
            pw = reader.nextLine();
            reader.close();
            
            File dbFile = new File("aws_db_host.txt");
            reader = new Scanner(dbFile);
            dbEp = reader.nextLine();
            reader.close();
        } catch (FileNotFoundException e){
            System.out.println("Error reading Db Credentials");
            System.exit(1);
            throw new RuntimeException(e);
        }
    }
    
    private void dbConnect(){
        try {
            dbConn = DriverManager.getConnection(dbEp, user, pw);
            System.out.println("Successfully connected to AWS DB as " + user);
        } catch (SQLException e) {
                System.out.println("SQL Error on opening connection!");
                System.out.println("SQLException: " + e.getMessage());
                System.out.println("SQLState: " + e.getSQLState());
                System.out.println("VendorError: " + e.getErrorCode());
                System.exit(1);
                throw new RuntimeException(e);
        }    
    }
    
    private void dbDisconnect(){
        if (dbConn != null)
        {
            try {
                dbConn.close();
                dbConn = null;
                System.out.println("Closed AWS DB Connection successfully");
            } catch (SQLException e){
                    System.out.println("SQL Error on closing connection!");
                    System.out.println("SQLException: " + e.getMessage());
                    System.out.println("SQLState: " + e.getSQLState());
                    System.out.println("VendorError: " + e.getErrorCode());
                    System.exit(1);
                    throw new RuntimeException(e);
            }
        }    
    }
    
    public void onMessage(Message m){  
        String modMsg;
        try{  
            TextMessage msg=(TextMessage)m;  
      
            modMsg = msg.getText().replaceAll("<DISAHeader>.*</DISAHeader>","");
            //System.out.println("following message is received:"+modMsg);
            processMessage(modMsg);
        } catch(JMSException e){
            System.out.println(e);
            System.exit(1);
            throw new RuntimeException(e);
        } catch (Exception e){
                System.out.println(e);
                System.exit(1);
        }
    }
    
    private void processMessage(String rawXml){
        Document xmlInput = parseXml(rawXml);
        String msgType = xmlInput.getDocumentElement().getFirstChild().getNodeName();
        String msgTime = xmlInput.getElementsByTagName("msgTime").item(0).getTextContent();
        String msgSource = xmlInput.getElementsByTagName("msgSrc").item(0).getTextContent();
        int scId = Integer.parseInt(xmlInput.getElementsByTagName("scId").item(0).getTextContent());
        //System.out.println("msgType = " + msgType + " ,msgTime = " + msgTime);
        Timestamp sqlTime = null;
        java.util.Date date;
        int seriesSfduCount = 0;
        try{
            date = new SimpleDateFormat("yyyy-MM-dd'T'HH:mm:ss").parse(msgTime);
            sqlTime = new Timestamp(date.getTime());
        } catch (ParseException e) {
            System.out.println(e);
            System.exit(1);
            throw new RuntimeException(e);
        }
        if (msgType.endsWith("Series")){
            seriesSfduCount = Integer.parseInt(xmlInput.getElementsByTagName("seriesSfduCount").item(0).getTextContent());
        }
        //System.out.println("sqlTime = " + sqlTime.toString() + " ,seriesSfduCount = " + seriesSfduCount );
        writeToDb(rawXml, msgType, sqlTime, msgSource, scId, seriesSfduCount);
    }
    
    private Document parseXml(String input){
        try {
            DocumentBuilderFactory factory = DocumentBuilderFactory.newInstance();
            DocumentBuilder builder = factory.newDocumentBuilder();
            Document document = builder.parse(new InputSource(new StringReader(input)));
            return document;
        } catch (IOException | ParserConfigurationException | SAXException e) {
            System.exit(1);
            throw new RuntimeException(e);
        }
    }    
    
    private void writeToDb(String rawXml, String msgType, Timestamp msgTime, String msgSource, int scId, int seriesSfduCount){
        try{
            PreparedStatement sqlInsert = dbConn.prepareStatement("INSERT INTO dcdAcct.raw_acct (msg_time, msg_type, msg_source, scId, accountability, seriesSfduCount) VALUES(?,?,?,?,?,?)");
            sqlInsert.setTimestamp(1, msgTime);
            sqlInsert.setString(2, msgType);
            sqlInsert.setString(3, msgSource);
            sqlInsert.setInt(4, scId);
            sqlInsert.setString(5, rawXml);
            sqlInsert.setInt(6, seriesSfduCount);
            sqlInsert.executeUpdate();
            sqlInsert.close();
        }
        catch (SQLException e){
                System.out.println("SQL Error on inserting row!");
                System.out.println("SQLException: " + e.getMessage());
                System.out.println("SQLState: " + e.getSQLState());
                System.out.println("VendorError: " + e.getErrorCode());
                System.exit(1);
                throw new RuntimeException(e);
        }
    }    
} 