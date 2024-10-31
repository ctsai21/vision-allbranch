import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.nio.file.Paths;
import java.util.Properties;
import com.rabbitmq.client.*;
import java.io.*;
import java.util.Scanner;
import java.util.concurrent.TimeoutException;

public class RabbitmqConsumer {
    private static final String QUEUE_NAME = "DCD";
    private static String username = "";
    private static String password = "";
    private static void getMspCredentials() {
        try {
            File mspCred = new File("rabbitmq_credentials.txt");
            Scanner reader = new Scanner(mspCred);
            username = reader.nextLine();
            password = reader.nextLine();
            reader.close();
        } catch (FileNotFoundException e) {
            System.out.println("Error reading MSP Credentials from rabbitmq_credentials.txt");
            System.err.println(e.getMessage());
            System.exit(1);
        }
    }

    public static void main(String[] args) {
        try {
            // Get MSP Credentials from credential file
            getMspCredentials();

            // Connection variables
            String hostname;
            int port;
            String vhost;

            // Load connection variables from property file
            System.out.println("Start reading property file");
            Properties properties = new Properties();
            try (InputStream input = Files.newInputStream(Paths.get("rabbitmq.properties"))) {
                properties.load(input);
                hostname = properties.getProperty("hostname");
                port = Integer.parseInt(properties.getProperty("port"));
                vhost = properties.getProperty("vhost");
            } catch (IOException e) {
                System.err.println("Cannot open property file: " + e.getMessage());
                return;
            } catch (NumberFormatException e) {
                System.err.println("Error reading port number: " + e.getMessage());
                return;
            }
            System.out.println("Finish reading property file");

            // Set connection parameters
            ConnectionFactory factory = new ConnectionFactory();
            factory.useSslProtocol();
            factory.setHost(hostname);
            factory.setPort(port);
            factory.setVirtualHost(vhost);
            factory.setUsername(username);
            factory.setPassword(password);

            // Connect to RabbitMQ server
            Connection connection = factory.newConnection();
            Channel channel = connection.createChannel();
            channel.queueDeclare(QUEUE_NAME, true, false, false, null);

            // Create a MyListener object to process each received message in the deliverCallback function
            MyListener listener = new MyListener();
            DeliverCallback deliverCallback = (consumerTag, delivery) -> {
                String message = new String(delivery.getBody(), StandardCharsets.UTF_8);
                // NOTE: Can uncomment this for debugging
                // System.out.println("Received '" + message + "'");
                listener.onMessage(message);
            };

            // Start consuming message using the deliverCallback function
            channel.basicConsume(QUEUE_NAME, true, deliverCallback, consumerTag -> { });
            System.out.println("Processing messages. To exit press CTRL+C");

            // Setup shutdown hook
            Runtime.getRuntime().addShutdownHook( new Thread() {
                @Override
                public void run() {
                    try
                    {
                        System.out.println("Starting Shutdown");
                        listener.exit();
                        channel.close();
                        connection.close();
                        System.out.println("Shutdown Complete");
                    }
                    catch(IOException | TimeoutException e)
                    {
                        System.err.println(e.getMessage());
                    }
                }
            });
        } catch(Exception e) {
            System.err.println(e.getMessage());
        }
    }
}