(define (domain household-food-prep-C5)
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

    (:action pick-up-object-from-surface
        :parameters (?o - small-object ?s - surface)
        :precondition (and
            (on ?o ?s)
            (handempty)
        )
        :effect (and
            (not (on ?o ?s))
            (holding ?o)
            (not (handempty))
            (clear ?s)
        )
    )

    (:action pick-up-object-from-appliance
        :parameters (?o - small-object ?a - appliance)
        :precondition (and
            (on ?o ?a)
            (handempty)
        )
        :effect (and
            (not (on ?o ?a))
            (holding ?o)
            (not (handempty))
            (clear ?a)
        )
    )

    (:action pick-up-object-from-container
        :parameters (?o - small-object ?c - container)
        :precondition (and
            (in ?o ?c)
            (not (closed ?c))
            (handempty)
        )
        :effect (and
            (not (in ?o ?c))
            (holding ?o)
            (not (handempty))
        )
    )

    (:action put-object-on-surface
        :parameters (?o - small-object ?s - surface)
        :precondition (and
            (holding ?o)
            (clear ?s)
        )
        :effect (and
            (not (holding ?o))
            (handempty)
            (on ?o ?s)
            (not (clear ?s))
        )
    )

    (:action put-object-on-appliance
        :parameters (?o - small-object ?a - appliance)
        :precondition (and
            (holding ?o)
            (clear ?a)
        )
        :effect (and
            (not (holding ?o))
            (handempty)
            (on ?o ?a)
            (not (clear ?a))
        )
    )

    (:action put-object-into-container
        :parameters (?o - small-object ?c - container)
        :precondition (and
            (holding ?o)
            (not (closed ?c))
        )
        :effect (and
            (not (holding ?o))
            (handempty)
            (in ?o ?c)
        )
    )

    (:action open-container
        :parameters (?c - container)
        :precondition (closed ?c)
        :effect (not (closed ?c))
    )

    (:action close-container
        :parameters (?c - container)
        :precondition (not (closed ?c))
        :effect (closed ?c)
    )

    (:action clean-food-with-utensil
        :parameters (?f - food ?s - surface ?u - utensil)
        :precondition (and
            (on ?f ?s)
            (holding ?u)
        )
        :effect (clean ?f)
    )

    (:action slice-food-with-utensil
        :parameters (?f - food ?s - surface ?u - utensil)
        :precondition (and
            (on ?f ?s)
            (clean ?f)
            (holding ?u)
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
