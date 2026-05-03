package com.example.order_demo.config;

import io.swagger.v3.oas.models.OpenAPI;
import io.swagger.v3.oas.models.info.Info;
import io.swagger.v3.oas.models.info.Contact;
import org.springframework.context.annotation.Bean;
import org.springframework.context.annotation.Configuration;

////@Configuration
//public class OpenApiConfig {
//
//    @Bean
//    public OpenAPI customOpenAPI() {
//        return new OpenAPI()
//                .info(new Info()
//                        .title("Order & User API")
//                        .version("1.0")
//                        .description("Spring Boot REST API for managing orders and users")
//                        .contact(new Contact()
//                                .name("Cursor Demo")
//                                .email("demo@cursor.org")));
//    }
//}
//@Configuration
public class OpenApiConfig {
    @Bean
    public OpenAPI customOpenAPI() {
        return new OpenAPI()
                .info(new Info().title("Order API").version("1.0"));
    }
}