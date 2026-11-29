(define (domain household-food-prep-C6)
    (:requirements :strips :typing :negative-preconditions)
    (:types
        object
        small-object - object
        food - small-object
        utensil - small-object
        container - small-object
        location - object
        surface - location
        appliance - location
    )
    (:predicates
        (clean ?f - food)
        (clear ?l - location)
        (closed ?c - container)
        (cooked ?f - food)
        (handempty)
        (in ?obj - small-object ?c - container)
        (on ?obj - small-object ?l - location)
        (powered-on ?a - appliance)
        (sliced ?f - food)
        (holding ?o - small-object)
    )

    (:action move-surface-to-surface
        :parameters (?o - small-object ?s1 - surface ?s2 - surface)
        :precondition (and
            (on ?o ?s1)
            (clear ?s2)
        )
        :effect (and
            (not (on ?o ?s1))
            (clear ?s1)
            (on ?o ?s2)
            (not (clear ?s2))
        )
    )

    (:action move-surface-to-appliance
        :parameters (?o - small-object ?s - surface ?a - appliance)
        :precondition (and
            (on ?o ?s)
            (clear ?a)
        )
        :effect (and
            (not (on ?o ?s))
            (clear ?s)
            (on ?o ?a)
            (not (clear ?a))
        )
    )

    (:action move-appliance-to-surface
        :parameters (?o - small-object ?a - appliance ?s - surface)
        :precondition (and
            (on ?o ?a)
            (clear ?s)
        )
        :effect (and
            (not (on ?o ?a))
            (clear ?a)
            (on ?o ?s)
            (not (clear ?s))
        )
    )

    (:action move-surface-to-container
        :parameters (?o - small-object ?s - surface ?c - container)
        :precondition (and
            (on ?o ?s)
            (not (closed ?c))
        )
        :effect (and
            (not (on ?o ?s))
            (clear ?s)
            (in ?o ?c)
        )
    )

    (:action move-container-to-surface
        :parameters (?o - small-object ?c - container ?s - surface)
        :precondition (and
            (in ?o ?c)
            (not (closed ?c))
            (clear ?s)
        )
        :effect (and
            (not (in ?o ?c))
            (on ?o ?s)
            (not (clear ?s))
        )
    )

    (:action move-container-to-appliance
        :parameters (?o - small-object ?c - container ?a - appliance)
        :precondition (and
            (in ?o ?c)
            (not (closed ?c))
            (clear ?a)
        )
        :effect (and
            (not (in ?o ?c))
            (on ?o ?a)
            (not (clear ?a))
        )
    )

    (:action open-container
        :parameters (?c - container)
        :precondition (and (closed ?c) (handempty))
        :effect (not (closed ?c))
    )

    (:action close-container
        :parameters (?c - container)
        :precondition (and (not (closed ?c)) (handempty))
        :effect (closed ?c)
    )

    (:action clean-food
        :parameters (?f - food ?s - surface)
        :precondition (on ?f ?s)
        :effect (clean ?f)
    )

    (:action slice-food
        :parameters (?f - food ?s - surface)
        :precondition (and
            (on ?f ?s)
            (clean ?f)
        )
        :effect (sliced ?f)
    )

    (:action cook-food
        :parameters (?f - food ?a - appliance)
        :precondition (and
            (on ?f ?a)
            (clean ?f)
            (sliced ?f)
            (powered-on ?a)
        )
        :effect (cooked ?f)
    )

    (:action power-on-appliance
        :parameters (?a - appliance)
        :precondition (not (powered-on ?a))
        :effect (powered-on ?a)
    )

    (:action power-off-appliance
        :parameters (?a - appliance)
        :precondition (powered-on ?a)
        :effect (not (powered-on ?a))
    )
)
