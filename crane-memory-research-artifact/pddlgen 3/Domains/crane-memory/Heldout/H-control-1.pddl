(define (problem hc1)
  (:domain crane-memory)
  (:objects
    c1 - crane
    t1 - table
    a b c - block
  )
  (:init
    (handempty c1)
    (ontable a t1)
    (ontable b t1)
    (ontable c t1)
    (clear a)
    (clear b)
    (clear c)
  )
  (:goal (and
    (on a b)
    (on b c)
  ))
)
