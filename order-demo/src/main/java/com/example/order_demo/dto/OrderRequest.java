package com.example.order_demo.dto;

import com.example.order_demo.entity.Order;
import jakarta.validation.constraints.Min;
import jakarta.validation.constraints.NotBlank;
import jakarta.validation.constraints.NotNull;
import lombok.Data;


@Data
public class OrderRequest {
    @NotNull(message = "userId is required")
    private Long userId;

    @NotBlank(message = "productName is required")
    private String productName;

    @NotNull(message = "quantity is required")
    @Min(value = 1, message = "quantity must be at least 1")
    private Integer quantity;

    private String status; // optional, defaults to PENDING

    public Order toEntity() {
        Order order = new Order();
        order.setUserId(this.userId);
        order.setProductName(this.productName);
        order.setQuantity(this.quantity);
        order.setStatus(this.status != null ? this.status : "PENDING");
        return order;
    }
}