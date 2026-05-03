package com.example.order_demo.config;


import com.example.order_demo.entity.Order;
import com.example.order_demo.entity.User;
import com.example.order_demo.repository.OrderRepository;
import com.example.order_demo.repository.UserRepository;
import org.springframework.boot.CommandLineRunner;
import org.springframework.stereotype.Component;

@Component
public class DataLoader implements CommandLineRunner {

    private final UserRepository userRepository;
    private final OrderRepository orderRepository;

    public DataLoader(UserRepository userRepository, OrderRepository orderRepository) {
        this.userRepository = userRepository;
        this.orderRepository = orderRepository;
    }

    @Override
    public void run(String... args) {
        // Create users
        User user1 = new User(null, "Alice Johnson", "alice@example.com");
        User user2 = new User(null, "Bob Smith", "bob@example.com");
        userRepository.save(user1);
        userRepository.save(user2);

        // Create orders
        Order order1 = new Order(null, user1.getId(), "Laptop", 1, "SHIPPED");
        Order order2 = new Order(null, user1.getId(), "Mouse", 2, "PENDING");
        Order order3 = new Order(null, user2.getId(), "Keyboard", 1, "DELIVERED");
        orderRepository.save(order1);
        orderRepository.save(order2);
        orderRepository.save(order3);

        System.out.println("✅ Sample data loaded: 2 users, 3 orders");
    }
}
